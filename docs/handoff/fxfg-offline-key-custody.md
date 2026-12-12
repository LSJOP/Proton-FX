# FXFG 签名身份：所有者离线恢复操作

本工具没有网络调用，不建立 GitHub 环境、密钥、ref、工作流或发布。
请由所有者坐在 Mac 前亲自输入口令。不要把步骤交给有日志或屏幕录制的
远程代理，也不要把口令或明文私钥发到聊天、仓库或普通文件。
唯一加密备份交付例外是下述明确获准、单独复核的所有者私聊附件。

## 1. 生成并验证离线备份

- 仅使用所有者确认过的独立物理介质，已开启 APFS 加密，已解锁，
  已启用文件所有权。不要选如 `Thunderbolt2TB` 的共享研发盘、
  任何装载磁盘映像或同步目录。本工具不格式化、解锁、修改权限或
  自动选择磁盘。查不到可信设备身份会失败，不继续生成。
- 从已审阅的本地工具 checkout 运行：

  ```shell
  python3 -B scripts/fxfg_key_custody.py create '/Volumes/你的独立恢复介质'
  ```

- 在终端确认 `CREATE`。用独立、高熵且不复用的口令（至少 20 字符；
  建议随机生成或多词随机口令），输入两次后，再输入一次做恢复演练。
  输入不回显；不经过命令参数、环境变量、日志或文件。
- 生成用本机 Homebrew OpenSSL 3/4 的 Ed25519。标准加密 PKCS#8
  使用 PBES2/PBKDF2-HMAC-SHA256（600,000 次、16 字节随机盐）与
  AES-256-CBC；完整性来自独立核对的密文 SHA-256 和已固定的公钥
  指纹，不把 CBC 当作带认证加密。工具先解密并核对精确私钥及
  RFC 8410 公钥，再以 0600 独占写入 `fxfg-ed25519-recovery.pkcs8.pem`，
  刷盘并从介质读回核验。不覆盖已有备份；错误中断后的残件不会被
  自动删除，也不能用于启用签名。
- 保存终端输出的三项**公开**数据：`public_key_base64`、
  `public_sha256`（32 字节原始公钥指纹）及 `ciphertext_sha256`。
  加密介质拔出离线保存，口令与介质分开保管。独立记录的公钥与
  备份 SHA-256 可以提供给双方代码审阅者；不要提供密文文件或口令。
- 不在普通文件写入明文密钥。密钥和口令操作期间仍存在于本机进程
  内存，包括操作系统可能产生的内存副本；不是对被控系统、调试器
  或取证的保护。请用自己信任的、已更新且未录制的 Mac。

## 2. 拔出后重新验证

在重新插入并解锁同一介质后，用上一步**独立保存**的两个 SHA-256：

```shell
python3 -B scripts/fxfg_key_custody.py check '/Volumes/你的独立恢复介质' \
  --expected-public-sha256 '<公钥指纹>' \
  --expected-ciphertext-sha256 '<密文 SHA-256>'
```

确认恢复成功并与原公钥完全一致后再批准托管。无须重复生成密钥，
不要用备份现算值替代独立记录。

## 可选：为所有者私聊准备加密附件

若采用已授权的加密附件交付，**不要与步骤 1 重复生成**。如已存在
合格备份，保留原密钥，不运行创建步骤。若尚无密钥且明确选择附件
路线，从可信的 Mac 本地终端运行：

```shell
python3 -B scripts/fxfg_key_custody.py attachment-create
```

输入 `ATTACH`，所有者直接在不回显的终端输入自己的口令两次，
再输入一次完成解密恢复测试。工具在 /private/tmp 新建所有者独占
的 0700 目录，只把已解密核实过的 0600 **密文**刷盘读回，不接受
自选路径、同步目录、移动卷、链接、已存在的目标文件或作为暂存的
工作区。口令/明文私钥始终不经附件或 stdout。

只交付输出行 `ciphertext_attachment` 指定的单个 PEM 文件到已核验的
所有者一对一 ChatGPT 附件，以及公开的公钥和两个 SHA-256。不要打包
暂存目录、分享链接至他人、上传到 GitHub 或另一个网盘。此工具不会
自己上传。核对附件上传时的 SHA-256 和接收者；所有者下载后离线保存，
不要在聊天中回传口令/私钥。临时文件的删除要在已核实离线副本和必要
的密钥注入之后进行；本工具不擅自删除。

同一暂存文件可在创建后用以下只读操作再次验证：

```shell
python3 -B scripts/fxfg_key_custody.py attachment-check '/private/tmp/<工具输出的目录>' \
  --expected-public-sha256 '<公钥指纹>' \
  --expected-ciphertext-sha256 '<密文 SHA-256>'
```

在后续托管已获得审批并就绪时，可用
`attachment-emit-for-sealed-transfer` 对同一目录执行第 3 步的
匿名管道交付。该命令不上传文件，也不应在接收方未审阅时运行。

## 3. 以后仅由所有者注入已审阅托管

**不要在签名工作流、精确 ref 和隔离环境验收前执行。** GitHub 受保护
`fxfg-signing` 环境必须匹配已审阅的签名代码，且批准人、分支限制、
运行器和源/产物验证都已确认；稳定版或启动器签名环境不是目标。
在正式环境准备好后，先关闭终端转录和 shell trace，启用 `pipefail`。
用相同的两个预期哈希切换到 `emit-for-sealed-transfer`，只接到审阅过的
GitHub Secret 接收命令：

```shell
set -o pipefail
python3 -B scripts/fxfg_key_custody.py emit-for-sealed-transfer '/Volumes/你的独立恢复介质' \
  --expected-public-sha256 '<公钥指纹>' \
  --expected-ciphertext-sha256 '<密文 SHA-256>' |
  gh secret set FXFG_SIGNING_KEY_BASE64 --repo LSJOP/Proton-FX --env fxfg-signing
```

工具要求本机前台终端、确认 `TRANSFER`、两项 SHA-256 均匹配，才将
32 字节 Ed25519 原始私钥的 Base64 只写到管道。不要使用 `tee`、
重定向文件、命令替换或粘贴密钥。Utility 只写匿名管道，不能审查另一
端实际运行的程序，接收命令必须由所有者本人核对。检查命令结果；
取消/错误后严禁以“秘密已设”继续，不要重复盲设。正式工作流应解码
为恰好 32 字节，对照已审阅公开指纹，再调用 `sign-approved`。
这里只交付工具与方法，尚未实际生成生产密钥、上传或启用签名。
