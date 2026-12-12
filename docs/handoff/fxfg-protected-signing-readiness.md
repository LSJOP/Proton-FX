# FXFG protected signing readiness (inactive)

This is a local workflow candidate, **not** a configured signing job or
approval to sign. The candidate runs only from a non-forced owner push to a
separately protected exact `fxfg-signing` branch. The ref and all approved
intake inputs are deliberately absent. Do not touch main to register
`workflow_dispatch`: no manual or default-branch trigger is needed.
The gate treats the current unsigned DEV tree as non-shipping.

## Hosted candidate prerequisites

- Review this exact commit (including the build-time workflow and verifier),
  then configure repository rules that make `fxfg-signing` protected.
  Preserve the existing environment's exact ref restriction and owner
  reviewer and verify the protection behavior before adding custody secrets.
  The workflow checks owner actor and triggering actor, exact ref and exact
  checked-out event SHA. No push or activation has been done.
- The accepted build would have to produce an immutable, reviewed
  `fxfg-accepted-signing-inputs` artifact from `checks.yml` on canonical
  `dev/fxfg`. Existing compile/fixture artifacts are not this. Public repo
  artifacts can be visible to other authorized GitHub users; **never** use
  this route to upload private evidence, accounts/credentials, diagnostic
  secrets or unpublished payload not approved for Actions visibility. Use a
  reviewed, redacted evidence record with immutable proof hashes kept
  privately. If the accepted inputs cannot be exposed through this route,
  use the isolated owner-held offline signer.
- Create a reviewed `.github/fxfg-signing/approved.json` in the exact signer
  ref, only after those inputs exist. Schema 1 keys: numeric `runId`,
  `runAttempt`, `artifactId`, `workflowId`, full hex `sourceCommit`, and
  SHA-256 hex `archiveSHA256`, `approvalSHA256`,
  `ownerReceiveKeySHA256`. Store the SHA-256 of the exact descriptor bytes
  in the protected environment variable `FXFG_OWNER_INTAKE_SHA256` via an
  independently reviewed operation; the descriptor cannot authorize
  its own replacement. The intake validates exact repo, workflow/branch,
  run/attempt and date interval, archive metadata/hash and ZIP bounds.
  It will fail closed on unrecognized GitHub artifact storage or layout.
- To keep plaintext signing output off public artifact storage, the owner
  must independently supply and pin a separate 3072- or 4096-bit RSA public
  receiving key, keeping the corresponding private key outside Actions.
  The only workflow artifact is a short-lived RSA-OAEP SHA-256 encrypted
  detached signature. No plaintext signature, payload, key, receipt, or
  evidence is uploaded by the signer. Recover the signature privately
  with the matching owner RSA PEM private key, then run the independent
  FXFG verifier over the exact retained feed and payload. RSA is solely
  output confidentiality; Ed25519 still signs the component bytes.
- The current checkout cannot sign: there is no approved intake descriptor,
  approved artifact, configured receiver, or independently pinned review.
  Absent these, even a valid production signing secret is not consumed.

## Inputs and authority

- Review the exact source commit, evidence and component acceptance
  independently. Every manifest acceptance flag must be true, but assertions
  inside an artifact are not an approval. Record SHA-256 of the original feed
  bytes, exact evidence bytes, raw 32-byte Ed25519 public key and the exact
  component version/source commit in `approval.json`. The independently
  reviewed SHA-256 of that original approval file must come from the
  protected reviewer/custody record, **not** the artifact or runner that
  built it. An attacker must not be able to substitute both approval and
  that expected digest.
- The first production manifest must sign `"renderExtent":{"width":1920,"height":1080}`
  together with the rest of the manifest. `preflight` and `sign-approved`
  reject a missing or different extent before reading any private key;
  verification also requires the extent for `0.1.0-beta.1`. This limits
  delivery; runtime must still verify the actual native game drawable
  separately and fall back to original presentation on mismatch.
- Resolve one successful reviewed `LSJOP/Proton-FX` artifact using exact
  Actions run/artifact ID and expected archive digest. Independently check
  source repository, run head SHA, reviewed build workflow identity, artifact
  name, expiry, size and digest. No URLs from the artifact or user-interpolated
  shell; use narrowly scoped repository artifact reads. The trusted staging
  adapter must bound compressed and extracted size before writes, reject
  unexpected top-level files, symlinks, hard links, traversal, duplicates
  and case collisions, and lift nothing executable into the runner's source
  or PATH. Do not execute the runtime payload, archive-provided scripts or
  a helper supplied by the build artifact.
- The reviewed signer code is independent of the downloadable artifact.
  Resolve the exact reviewer-approved signer commit on the protected
  `fxfg-signing` ref. Check out only this commit, no submodules, no persistent
  credentials. Use a reviewed, pinned checkout implementation and trusted
  system Swift compiler. Verify GitHub required reviewers/ref rules and
  credential/secret isolation before enabling a workflow.

## Protected job shape, after owner prerequisites

1. Prepare a disposable private staging directory with fixed paths for
   `feed.json`, `payload/`, `approval.json`, `evidence` and independently
   authorized `fxfg-public.raw`. Fetch, bound and validate exact archive and
   evidence inputs **without a key**. Compile the reviewed checked-out Swift
   source, and invoke:

   ```text
   fxfg_delivery preflight FEED PAYLOAD APPROVAL EVIDENCE PINNED_PUBLIC_KEY APPROVAL_SHA256
   ```

   This computes the full inventory of the staged tree and fails closed on
   missing/bad bytes, invalid wire compatibility, revoked/expired/unaccepted
   candidates and mismatched incoming approval/evidence/pin. It has no
   secret access and creates no signature.
2. The separate secret-bearing job runs only for the canonical repository
   and exact reviewed `refs/heads/fxfg-signing` signer SHA on a disposable
   macOS ARM64 runner with the protected environment's required review.
   Declare only `contents: read` and `actions: read` if required for exact
   artifact retrieval. No contents, release, deployment or OIDC writes;
   no PR, fork, schedule, remote source execution, or automatic publishing.
   Do not put secrets in job-wide variables, artifact paths, command-line
   values, step outputs, logs, debug tracing or signed feed data.
3. An owner-approved custody adapter supplies the Ed25519 raw private file
   through a restricted temporary path for **only** the sign step. Leave
   that adapter unconfigured pending encrypted offline recovery and owner
   approval. The key file must be a mode 0600 owner-only regular file
   outside the input/output trees; arrange cleanup on every exit and do
   not cache the workspace. No fixture, app, Apple, or Stable key.
   Invoke the protected entry point, never the backward-compatible
   standalone `sign` command:

   ```text
   fxfg_delivery sign-approved FEED PAYLOAD APPROVAL EVIDENCE PINNED_PUBLIC_KEY APPROVAL_SHA256 PRIVATE_KEY_PATH SIG_OUT
   fxfg_delivery verify FEED PAYLOAD SIG_OUT PINNED_PUBLIC_KEY
   ```

   Use a fresh output path; `sign-approved` rechecks the immutable external
   approval digest and payload before opening the private path, then checks
   private/public correspondence and verifies its own signature. The only
   signature is detached base64 Ed25519 over the exact original feed bytes.
   Seal only the detached signature to the independently pinned owner
   receiving key; never upload a staging directory or evidence/approval
   inputs by wildcard. Signer carries no publication or feed maintenance
   credentials; a separate publisher verifies exact signed bytes, authenticates
   the owner authorization with release gates, and publishes the immutable
   payload before updating manifest and signature together.

Do not infer that step 2 can be dispatched on a new ref just because the
file exists: verify an owner-approved exact-ref trigger mechanism and
GitHub registration without editing main. If a suitable hosted trigger,
archive adapter or custody is unavailable, use an owner-held offline
isolated signer with the same `sign-approved` command and an independently
reviewed hash. No production deployment is configured here.
