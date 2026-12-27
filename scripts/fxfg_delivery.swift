#!/usr/bin/env swift
import CryptoKit
import Foundation

// Package/sign/verify the launcher's raw Ed25519 wire format. A release or
// signing job must establish the truth of the acceptance record independently.
struct DeliveryError: Error, CustomStringConvertible {
    let description: String
    init(_ description: String) { self.description = description }
}
func require(_ condition: Bool, _ message: String) throws {
    guard condition else { throw DeliveryError(message) }
}
func hash(_ bytes: Data) -> String {
    SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
}
struct Inventory: Codable, Equatable {
    let path, sha256: String
    let bytes: Int64
}
struct Acceptance: Codable {
    let realGame, p0Fixed: Bool
    let fiveMinutes: Bool? // Legacy receipts only; do not set this for a two-minute run.
    let targetWindow, basicQuality, dynamicControl, safeFallback, officialRestore, launcherIndependent: Bool
    var stabilitySeconds: Int? = nil // Whole observed continuous seconds, rounded down.
    var passed: Bool {
        let stable = stabilitySeconds.map { $0 >= 120 } ?? (fiveMinutes == true)
        return realGame && p0Fixed && stable && targetWindow && basicQuality && dynamicControl && safeFallback && officialRestore && launcherIndependent
    }
}
struct RenderExtent: Codable, Equatable {
    let width, height: Int
}
struct GuestRuntime: Codable {
    let schema, windowProtocol, wineMetalSlots: Int
    let componentVersion, baseTool, wineMetalPESHA256, wineMetalELFSHA256: String
    let deploymentManifestSHA256, productionWindowEvidenceSHA256: String
}
struct GuestDeployment: Codable {
    let schema, windowProtocol, wineMetalSlots: Int
    let componentVersion, baseTool, wineMetalPESHA256, wineMetalELFSHA256: String
    let files: [String: String]
}
// A new experimental release changes one reviewed lock digest. The signer
// independently pins this file and also verifies the exact approval and run.
struct ReleaseBinding: Decodable {
    static let path = "Compatible/release.json"
    static let digest = "ff37af5389140c7e31b5f3877011907d87003eca3843d41c4d82f98d2bd25926"
    let schema: Int
    let profile, appVersion, appBuild, componentVersion, compatibleVersion: String
    let coreSource, environmentCommit, intent, fxVersion, fxBuild, fxGitCommit: String
    let officialWMTRSHA256, installerSHA256, inventory: String
    let pins: [String: String]

    func matches(_ m: Manifest) -> Bool {
        let actual = m.files.filter {
            $0.path.hasPrefix("Guest/") || $0.path.hasPrefix("Compatible/") ||
                ["libwmtr_host.dylib", "FXFGInputs.metallib"].contains($0.path)
        }.filter { $0.path != Self.path }
        return schema == 1 && m.releaseIntent == intent && m.version == componentVersion &&
            m.fxVersion == fxVersion && m.fxBuild == fxBuild && m.fxGitCommit == fxGitCommit &&
            m.officialWMTRSHA256 == officialWMTRSHA256 && m.channel == "beta" &&
            m.graphicsMode == "dx11-dxmt" && m.protonMode == "proton-fx-compatible-reclaim" &&
            hex(coreSource, 40) && hex(environmentCommit, 40) && hex(inventory, 64) &&
            pins["Compatible/installer.tar.gz"] == installerSHA256 &&
            actual.count == pins.count && actual.allSatisfy { pins[$0.path] == $0.sha256 } &&
            m.payloadBaseURL == nil && m.acceptance.realGame && m.acceptance.targetWindow &&
            m.acceptance.dynamicControl &&
            m.guestRuntime.map { $0.productionWindowEvidenceSHA256 != String(repeating: "0", count: 64) } == true
    }
}
struct Manifest: Codable {
    let schema: Int
    let version, channel, sourceCommit, fxVersion, fxBuild, fxGitCommit, officialWMTRSHA256: String
    let wmtrABI, controlSchema: Int
    let minimumMacOS, architecture, protonMode, graphicsMode: String
    let acceptance: Acceptance
    let files: [Inventory]
    let payloadBaseURL: URL?
    let renderExtent: RenderExtent?
    let guestRuntime: GuestRuntime?
    let releaseIntent: String?
    // This narrowly scoped exception records an experimental product decision.
    // It is not a claim that any measured performance or other check passed.
    var releaseEligible: Bool {
        guard let releaseIntent else { return acceptance.passed }
        return releaseIntent == "hd2fxnative-beta.8-experimental" && channel == "beta" && version == "0.1.0-beta.1"
            && fxVersion == "1.10.1" && fxBuild == "1.10.1"
            && payloadBaseURL == nil && acceptance.realGame && acceptance.targetWindow
            && guestRuntime.map { $0.productionWindowEvidenceSHA256 != String(repeating: "0", count: 64) } == true
            && files.contains { $0.path == "libwmtr_host.dylib" && $0.sha256 == "30fe4beff094ad22dc01c1989f0747183715e63ad6a9cb436cc98fe7238282d8" }
    }
}
struct Feed: Codable {
    let schema, revision: Int
    let channel: String
    let expires: Date
    let revoked: [String]
    let component: Manifest?
}
struct Approval: Decodable {
    let evidenceSHA256, feedSHA256, sourceCommit, componentVersion, signingKeySHA256: String
}
let fm = FileManager.default
let required = Set(["libwmtr_host.dylib", "FXFGInputs.metallib", "FG-Metal-LICENSE.txt", "FG-Metal-SOURCE.md"])
let maxFile = Int64(256 * 1024 * 1024)
let maxTotal = Int64(512 * 1024 * 1024)
func hex(_ value: String, _ length: Int) -> Bool {
    value.count == length && value.utf8.count == length &&
        value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
}
func safePath(_ path: String) -> Bool {
    !path.isEmpty && !path.contains(":") && !path.contains("\\") &&
        path.utf8.allSatisfy { (32...126).contains($0) } &&
        path.split(separator: "/", omittingEmptySubsequences: false).allSatisfy { !$0.isEmpty && $0 != "." && $0 != ".." }
}
func file(_ path: String) -> URL { URL(fileURLWithPath: path).standardizedFileURL }
func load(_ url: URL, max: Int64) throws -> Data {
    let attr = try fm.attributesOfItem(atPath: url.path)
    try require(attr[.type] as? FileAttributeType == .typeRegular, "expected regular file")
    let n = (attr[.size] as? NSNumber)?.int64Value ?? -1
    try require(n > 0 && n <= max, "file exceeds size limit or is empty")
    let data = try Data(contentsOf: url, options: .mappedIfSafe)
    try require(data.count == n, "file size changed during read")
    return data
}
func inventory(_ root: URL) throws -> [Inventory] {
    let rootAttr = try fm.attributesOfItem(atPath: root.path)
    try require(rootAttr[.type] as? FileAttributeType == .typeDirectory &&
        root.resolvingSymlinksInPath().standardizedFileURL.path == root.path,
        "payload root must be a real directory")
    guard let walker = fm.enumerator(at: root, includingPropertiesForKeys: nil, options: [.producesRelativePathURLs]) else {
        throw DeliveryError("cannot enumerate payload")
    }
    var result: [Inventory] = []
    var normalized = Set<String>()
    var total: Int64 = 0
    for case let url as URL in walker {
        let path = url.relativePath
        try require(safePath(path) && normalized.insert(path.lowercased()).inserted, "unsafe or case-colliding payload path")
        let entry = root.appendingPathComponent(path)
        let attr = try fm.attributesOfItem(atPath: entry.path)
        if attr[.type] as? FileAttributeType == .typeDirectory { continue }
        try require(attr[.type] as? FileAttributeType == .typeRegular &&
                    (attr[.referenceCount] as? NSNumber)?.intValue == 1, "links and special files not allowed in payload")
        let n = (attr[.size] as? NSNumber)?.int64Value ?? -1
        try require(n > 0 && n <= maxFile && total <= maxTotal - n && result.count < 128, "payload exceeds limits")
        let data = try load(entry, max: maxFile)
        result.append(.init(path: path, sha256: hash(data), bytes: Int64(data.count)))
        total += n
    }
    try require(required.isSubset(of: Set(result.map(\.path))), "required FXFG runtime files/notices missing")
    return result.sorted { $0.path < $1.path }
}
func decodeFeed(_ envelope: Data, root: URL, requiresProductionExtent: Bool = false) throws -> Feed {
    let feed = try JSONDecoder().decode(Feed.self, from: envelope)
    try require(feed.schema == 1 && feed.channel == "beta" && feed.revision >= 0 && feed.expires > Date(), "invalid or expired Beta feed")
    guard let m = feed.component else { throw DeliveryError("component delivery requires selected manifest") }
    try require(m.schema == 1 && m.channel == feed.channel && m.controlSchema == 1 && m.wmtrABI == 1 &&
        m.architecture == "arm64" && !m.fxVersion.isEmpty && !m.fxBuild.isEmpty &&
        !m.minimumMacOS.isEmpty && !m.protonMode.isEmpty && !m.graphicsMode.isEmpty &&
        m.version.range(of: #"^[0-9]+\.[0-9]+\.[0-9]+(-[A-Za-z0-9]+([.-][A-Za-z0-9]+)*)?$"#, options: .regularExpression) != nil &&
        hex(m.sourceCommit, 40) && hex(m.fxGitCommit, 10) && hex(m.officialWMTRSHA256, 64) &&
        !feed.revoked.contains(m.version), "component manifest is incompatible, revoked or not accepted")
    if requiresProductionExtent || ["0.1.0-beta.1", "0.1.0-beta.2"].contains(m.version) || m.renderExtent != nil {
        try require(m.renderExtent == RenderExtent(width: 1920, height: 1080),
                    "signed FXFG renderExtent must be exactly 1920x1080")
    }
    let actual = try inventory(root)
    try require(actual == m.files.sorted(by: { $0.path < $1.path }), "payload differs from exact signed inventory")
    if actual.contains(where: { $0.path.hasPrefix("Compatible/") }) {
        let bytes = try load(root.appendingPathComponent(ReleaseBinding.path), max: 16_384)
        try require(hash(bytes) == ReleaseBinding.digest, "unreviewed release binding")
        let binding = try JSONDecoder().decode(ReleaseBinding.self, from: bytes)
        try require(binding.matches(m), "wrong experimental release or payload")
    } else {
        try require(m.releaseEligible, "component manifest is incompatible, revoked or not accepted")
    }
    if requiresProductionExtent || ["0.1.0-beta.1", "0.1.0-beta.2"].contains(m.version) {
        guard let pair = m.guestRuntime else { throw DeliveryError("missing signed production Guest pair") }
        let companion = Set(["Guest/x86_64-windows/d3d11.dll", "Guest/x86_64-unix/winepulse.so",
                             "Guest/x86_64-windows/fxfg_window_v1.dll", "Guest/x86_64-unix/fxfg_window_v1.so"])
        try require(pair.schema == 1 && pair.windowProtocol == 1 && pair.wineMetalSlots == 147 &&
            pair.componentVersion == m.version && pair.baseTool == m.protonMode &&
            pair.baseTool.range(of: #"^[a-z0-9][a-z0-9.-]{0,95}$"#, options: .regularExpression) != nil &&
            [pair.wineMetalPESHA256, pair.wineMetalELFSHA256, pair.deploymentManifestSHA256,
             pair.productionWindowEvidenceSHA256].allSatisfy { hex($0, 64) } &&
            m.files.contains { $0.path == "Guest/compatibility.json" && $0.sha256 == pair.deploymentManifestSHA256 } &&
            companion.isSubset(of: Set(m.files.map(\.path))) &&
            !m.files.contains {
                let name = $0.path.lowercased()
                return name.hasPrefix("guest/") &&
                    ["winemetal.dll", "winemetal.so"].contains(name.split(separator: "/").last ?? "")
            }, "production Guest pair differs from the signed payload or includes vendor binaries")
        let bytes = try load(root.appendingPathComponent("Guest/compatibility.json"), max: 16_384)
        try require(hash(bytes) == pair.deploymentManifestSHA256, "Guest deployment receipt contents changed")
        let receipt = try JSONDecoder().decode(GuestDeployment.self, from: bytes)
        let expected = m.files.filter { companion.contains($0.path) }
        let files = expected.reduce(into: [String: String]()) {
            $0[String($1.path.dropFirst("Guest/".count))] = $1.sha256
        }
        try require(expected.count == companion.count && receipt.files == files &&
            receipt.schema == pair.schema && receipt.windowProtocol == pair.windowProtocol &&
            receipt.wineMetalSlots == pair.wineMetalSlots && receipt.componentVersion == pair.componentVersion &&
            receipt.baseTool == pair.baseTool && receipt.wineMetalPESHA256 == pair.wineMetalPESHA256 &&
            receipt.wineMetalELFSHA256 == pair.wineMetalELFSHA256,
            "Guest deployment receipt differs from the signed Guest runtime")
    }
    if let base = m.payloadBaseURL {
        let parts = URLComponents(url: base, resolvingAgainstBaseURL: false)
        let path = parts?.percentEncodedPath ?? ""
        let trimmed = path.hasSuffix("/") ? String(path.dropLast()) : path
        let components = trimmed.dropFirst().split(separator: "/", omittingEmptySubsequences: false).map(String.init)
        try require(parts?.scheme == "https" && parts?.host == "raw.githubusercontent.com" &&
            parts?.port == nil && parts?.user == nil && parts?.password == nil &&
            parts?.query == nil && parts?.fragment == nil && path.hasPrefix("/") &&
            !path.contains("%") && components.count >= 4 &&
            Array(components.prefix(2)) == ["LSJOP", "Proton-FX"] && hex(components[2], 40) &&
            safePath(components.dropFirst(3).joined(separator: "/")),
            "payload URL must pin an immutable Proton-FX commit on the approved origin")
    }
    return feed
}
func signature(_ path: String) throws -> Data {
    let data = try load(file(path), max: 128)
    guard let s = Data(base64Encoded: data), s.count == 64 else { throw DeliveryError("invalid detached signature") }
    return s
}
func approvedDelivery(_ feedPath: String, _ rootPath: String, _ approvalPath: String,
                      _ evidencePath: String, _ publicKeyPath: String, expectedApproval: String?) throws
    -> (feed: Data, component: Manifest, key: Curve25519.Signing.PublicKey) {
    let feed = try load(file(feedPath), max: 2 * 1024 * 1024)
    let component = try decodeFeed(feed, root: file(rootPath), requiresProductionExtent: expectedApproval != nil).component!
    let approvalBytes = try load(file(approvalPath), max: 64 * 1024)
    if let expectedApproval {
        try require(hex(expectedApproval, 64) && expectedApproval == hash(approvalBytes),
                    "approval bytes differ from the independently authorized SHA-256")
    }
    let approval = try JSONDecoder().decode(Approval.self, from: approvalBytes)
    let evidence = try load(file(evidencePath), max: 16 * 1024 * 1024)
    let pinned = try Curve25519.Signing.PublicKey(rawRepresentation: load(file(publicKeyPath), max: 32))
    try require(approval.evidenceSHA256 == hash(evidence) && approval.feedSHA256 == hash(feed) &&
        approval.sourceCommit == component.sourceCommit && approval.componentVersion == component.version &&
        approval.signingKeySHA256 == hash(pinned.rawRepresentation), "approval does not match feed, evidence or trusted key")
    if let pair = component.guestRuntime, expectedApproval != nil || ["0.1.0-beta.1", "0.1.0-beta.2"].contains(component.version) {
        try require(pair.productionWindowEvidenceSHA256 == approval.evidenceSHA256,
                    "production Guest window evidence differs from the independently approved evidence")
    }
    return (feed, component, pinned)
}
func signApprovedDelivery(_ request: (feed: Data, component: Manifest, key: Curve25519.Signing.PublicKey),
                          privateKeyPath: String, outputPath: String) throws {
    let keyURL = file(privateKeyPath)
    let keyAttr = try fm.attributesOfItem(atPath: keyURL.path)
    let mode = (keyAttr[.posixPermissions] as? NSNumber)?.intValue ?? 0o777
    try require(mode & 0o077 == 0 && keyAttr[.type] as? FileAttributeType == .typeRegular, "signing key must be private owner-only regular file")
    let privateKey = try Curve25519.Signing.PrivateKey(rawRepresentation: load(keyURL, max: 32))
    try require(privateKey.publicKey.rawRepresentation == request.key.rawRepresentation, "signing key differs from pinned FXFG identity")
    let sig = try privateKey.signature(for: request.feed)
    try require(request.key.isValidSignature(sig, for: request.feed), "local detached signature verification failed")
    try sig.base64EncodedData().write(to: file(outputPath), options: .withoutOverwriting)
}
func main(_ arguments: [String]) throws {
    switch arguments.first {
    case "inventory" where arguments.count == 2:
        let enc = JSONEncoder(); enc.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
        FileHandle.standardOutput.write(try enc.encode(inventory(file(arguments[1]))))
        FileHandle.standardOutput.write(Data([10]))
    case "sign" where arguments.count == 8:
        let request = try approvedDelivery(arguments[1], arguments[2], arguments[3], arguments[4], arguments[5], expectedApproval: nil)
        try signApprovedDelivery(request, privateKeyPath: arguments[6], outputPath: arguments[7])
    case "preflight" where arguments.count == 7:
        let request = try approvedDelivery(arguments[1], arguments[2], arguments[3], arguments[4], arguments[5], expectedApproval: arguments[6])
        print("FXFG proof and payload match reviewed approval for \(request.component.version), feed SHA-256 \(hash(request.feed)); not signed")
    case "sign-approved" where arguments.count == 9:
        // Recheck the independent digest in the secret-bearing stage instead
        // of trusting a preflight on inputs that could have changed.
        let request = try approvedDelivery(arguments[1], arguments[2], arguments[3], arguments[4], arguments[5], expectedApproval: arguments[6])
        try signApprovedDelivery(request, privateKeyPath: arguments[7], outputPath: arguments[8])
    case "verify" where arguments.count == 5:
        let feed = try load(file(arguments[1]), max: 2 * 1024 * 1024)
        let sig = try signature(arguments[3])
        let pinned = try Curve25519.Signing.PublicKey(rawRepresentation: load(file(arguments[4]), max: 32))
        try require(pinned.isValidSignature(sig, for: feed), "signature does not match pinned FXFG key and original feed bytes")
        let verified = try decodeFeed(feed, root: file(arguments[2]))
        print("Verified FXFG \(verified.component!.version) revision \(verified.revision), feed SHA-256 \(hash(feed))")
    default:
        throw DeliveryError("usage: fxfg_delivery.swift inventory PAYLOAD | preflight FEED PAYLOAD APPROVAL EVIDENCE PINNED_PUBLIC_KEY APPROVAL_SHA256 | sign-approved FEED PAYLOAD APPROVAL EVIDENCE PINNED_PUBLIC_KEY APPROVAL_SHA256 PRIVATE_KEY SIG_OUT | sign FEED PAYLOAD APPROVAL EVIDENCE PINNED_PUBLIC_KEY PRIVATE_KEY SIG_OUT | verify FEED PAYLOAD SIG PINNED_PUBLIC_KEY")
    }
}
do {
    try main(Array(CommandLine.arguments.dropFirst()))
} catch let error as DeliveryError {
    FileHandle.standardError.write(Data((error.description + "\n").utf8))
    exit(1)
} catch {
    // External errors can expose private signer paths. Keep workflow logs generic.
    FileHandle.standardError.write(Data("FXFG delivery operation failed\n".utf8))
    exit(1)
}
