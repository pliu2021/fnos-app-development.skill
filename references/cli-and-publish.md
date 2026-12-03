# CLI 工具、测试与发布流程

来源：`docs/cli/fnpack`、`docs/cli/appcentercli`、`docs/quick-started/*`、`docs/faq`。

## fnpack

用于创建项目和打包 `.fpk`，可在开发机或 fnOS 设备上使用。当前文档版本 1.3.3。

### 下载

| 平台 | 文件 |
|------|------|
| Windows x86 | `fnpack-1.3.3-windows-amd64` |
| Linux x86 | `fnpack-1.3.3-linux-amd64` |
| Linux ARM | `fnpack-1.3.3-linux-arm` |
| macOS Intel | `fnpack-1.3.3-darwin-amd64` |
| macOS Apple Silicon | `fnpack-1.3.3-darwin-arm64` |

下载基址：`https://static2.fnnas.com/fnpack/`

Linux/macOS 安装：

```bash
chmod +x fnpack-1.3.3-linux-amd64
sudo mv fnpack-1.3.3-linux-amd64 /usr/local/bin/fnpack
fnpack --help
```

macOS 首次运行若提示无法验证或显示 `killed`：确认来源后在「系统设置 → 隐私与安全性」点击「仍要打开/允许仍然打开」，再运行 `./fnpack --help`。`chmod +x` 解决权限，系统设置解决拦截；这与应用包签名是两套独立机制。

### 创建项目

```bash
fnpack create <appname>                              # 普通应用
fnpack create <appname> --without-ui true            # 无桌面入口的服务类
fnpack create <appname> --template docker            # Docker 应用
fnpack create <appname> --template docker --without-ui true
```

Docker 模板会生成 `docker-compose.yaml`、基础资源声明和生命周期脚本框架，打包前需按实际运行方式检查调整。

生成的项目结构：

```text
myapp/
├── app/
│   ├── ui/{config,images/}
│   └── docker/docker-compose.yaml
├── cmd/{main,install_init,install_callback,upgrade_init,upgrade_callback,
│        uninstall_init,uninstall_callback,config_init,config_callback}
├── config/{privilege,resource}
├── wizard/
├── manifest
├── ICON.PNG
└── ICON_256.PNG
```

### 打包

```bash
fnpack build                          # 使用已导入证书签名
fnpack build --directory <path>       # 指定项目目录
fnpack build --key ./developer.key --cert ./developer.crt
fnpack build --nosign                 # 仅本地调试，不能上架
```

打包前检查项：`manifest` 存在且含必要字段；`config/privilege` 和 `config/resource` 为合法 JSON；`ICON.PNG` 与 `ICON_256.PNG` 存在；`app/`、`cmd/`、`wizard/` 目录存在；声明 `desktop_uidir` 时对应目录必须存在。

建议把打包目录放在源码附近以便版本管理和自动化，在发布构建脚本中加入 `fnpack build`，发布前在测试设备安装 `.fpk` 验证。

### 证书

```bash
fnpack cert import -key ./developer.key -crt ./developer.crt   # 首次导入
fnpack cert import -crt ./developer.crt                        # 同私钥仅更新证书
fnpack cert status                                             # 查看本地状态
```

导入仅做本地校验，不代表证书未注销或属于当前账号；上传安装时仍会校验。用 `fnpack cert --help` 和 `fnpack build --help` 确认当前版本是否支持相关命令。

## appcenter-cli

fnOS 设备上的应用中心命令行工具，适合本地调试、重复安装测试和自动化；普通手动测试优先用应用中心界面。

```bash
appcenter-cli install-fpk myapp.fpk                 # 安装 FPK
appcenter-cli install-fpk myapp.fpk --env config.env # 带向导变量安装
appcenter-cli install-local                         # 在项目目录直接打包安装
appcenter-cli default-volume                        # 查看默认安装位置
appcenter-cli default-volume 1                      # 设置默认安装位置
appcenter-cli list                                  # 查看已安装应用
appcenter-cli start myapp
appcenter-cli stop myapp
```

向导变量文件示例：

```ini
wizard_admin_username=admin
wizard_database_type=sqlite
wizard_app_port=8080
wizard_agree_terms=true
```

含账号/密码/Token 的环境变量文件不要提交到代码仓库。发布前建议在干净设备上安装 `.fpk` 完成验证。

## 准备工作检查清单

- 专用 fnOS 测试设备（已完成初始化、管理员账号、网络可达、有可用存储空间），不要用存放重要数据的设备
- 开发电脑（IDE、终端、网络访问设备；按需安装 Node.js/Python/Java/Go 等）
- 管理员权限（安装/卸载本地包、测试安装入口、查看日志）
- `fnpack` 与 `appcenter-cli`
- 正式提交前：开发者中心账号已申请激活、OpenSSL、支持签名的 fnpack

## 本地调试工作流

1. 开发机上 `fnpack create <appname>` 创建项目
2. 编写代码和配置（manifest、privilege、resource、cmd、app/ui、wizard）
3. `fnpack build --nosign` 生成调试包
4. 把 `.fpk` 复制到 fnOS 设备
5. 用应用中心界面或 `appcenter-cli install-fpk` 安装测试
6. 查看日志、验证启停状态和入口

## 应用签名

正式提交前必须用当前开发者有效证书签名。

1. 确认工具：`openssl version`、`fnpack cert --help`、`fnpack build --help`
2. 在独立目录生成私钥和 CSR：

```bash
openssl req -new -newkey rsa:2048 -nodes -keyout developer.key -out developer.csr -subj "/CN=fnOS Development/O=fnOS/OU=P1"
chmod 600 developer.key
```

只上传 `developer.csr`，绝不上传或提交 `developer.key`，不放进应用项目或 `.fpk`。`-nodes` 生成无口令私钥，须限制权限并备份。

3. 登录开发者中心 `https://developer.fnnas.com/console`，进入证书管理页上传 CSR，下载签发的 `developer.crt`。一个开发者同时最多一张有效证书，证书不含私钥。
4. 导入并检查：`fnpack cert import -key ./developer.key -crt ./developer.crt`、`fnpack cert status`
5. 签名打包：`fnpack build`（或显式 `--key`/`--cert`）。fnpack 自动生成 `META-INF/signature.json`、`META-INF/checksums.json`、`META-INF/developer.crt`，无需手工创建。修改应用内容后必须重新打包签名。

注销与重新签发：私钥泄露时去中心注销；注销后旧证书不能用于新版本上架，已发布版本不受影响。重新签发要在**新目录**生成新私钥和 CSR，不要复用已泄露私钥。

常见问题：macOS `killed` 先查系统拦截；证书私钥未配置首次导入同时指定 `-key` 和 `-crt`；不匹配时不要混用不同批次文件；过期/注销重新处理后再打包；上传提示证书不一致时核对登录账号、签名证书和应用归属。

## 上架应用

1. 准备开发者账号（申请、审核、邮件激活）和签名包（`fnpack cert status`、`fnpack build`）
2. 准备发布材料：最终签名 `.fpk`、应用图标、截图（展示真实界面和核心流程，不用占位图）。应用信息如名称、描述、版本、维护者、系统版本范围、平台、更新说明都在 manifest 中，上架前核对准确
3. 验证最终包：在计划支持的系统版本和架构上测试安装、打开、运行、主要流程、数据 CRUD、越权访问、端口暴露；依赖外部服务/硬件/大模型时测试不可用、配置错误、资源不足的表现
4. 创建应用并上传：首次在开发者中心创建，更新时进入新版本页；可一次提交多个平台包；核对解析后的平台、版本、介绍、系统要求；解析失败包不进入审核，按页面原因处理后重新打包上传，不要改签名包内部文件
5. 提交审核：至少一个平台解析成功后，补截图、确认展示信息、填审核说明（说明核心功能、验证步骤、依赖条件、更新内容，不用于商店介绍）。审核期间内容不可编辑，结果邮件通知；未通过则修改后重提，已上架版本不受影响
6. 发布上线：审核通过后版本进入待发布状态，**必须执行「发布上线」才面向用户**。待发布期改包需撤销版本重提审核。更新时重新签名打包并重复流程

上架前检查清单：

- 用当前开发者有效证书签名，未用 `--nosign`
- 包名、平台、版本、系统要求正确
- 最终签名包完成安装、升级、卸载测试
- 商店介绍、截图、更新说明与实际一致
- 已填审核说明并准备发布安排

## 文档索引与 AI 辅助

- 文档索引：`https://developer.fnnas.com/llms.txt`
- 完整文档：`https://developer.fnnas.com/llms-full.txt`
- 每个文档/API 页面有「复制给 AI」按钮，复制 Markdown 正文、代码示例和来源链接
- 回答实现问题前先按问题从索引定位相关页面，依据文档中的接口、权限和生命周期规则作答；不要假设未公开接口可用，缺少信息时指出需确认的内容
