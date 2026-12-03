---
name: fnos-app-development
description: This skill should be used when building, packaging, testing, signing and publishing applications for 飞牛 fnOS (FNOS NAS), including .fpk packages, fnpack and appcenter-cli commands, manifest, privilege/resource config, lifecycle scripts, unified gateway, open API (JS SDK / backend API with TRIM_API_TOKEN), app signing and app-center submission. Triggers include 飞牛应用, fnOS 应用开发, fpk 打包, 应用中心上架, 统一网关, fnpack and appcenter-cli.
agent_created: true
---

# 飞牛 fnOS 应用开发

## Overview

提供飞牛 fnOS 应用开发的完整规范与工作流：从项目骨架、配置规范、生命周期脚本，到打包、本地测试、签名与上架。基于飞牛应用开放平台官方文档（developer.fnnas.com）。

## Scope and source of truth

- 官方文档索引：`https://developer.fnnas.com/llms.txt`；完整文档：`https://developer.fnnas.com/llms-full.txt`
- 每个文档/API 页面提供「复制给 AI」按钮，可获取 Markdown 正文、代码示例和来源链接
- 回答实现问题前，先按问题从索引定位相关页面，依据文档中的接口、权限和生命周期规则作答
- 不要假设未公开接口可用；缺少信息时明确指出需要确认的内容
- 文档是规范的一手来源；本 skill 的 references 是提炼后的速查，遇到细节冲突以官方文档为准

## Workflow decision tree

1. **Scaffold a new app** → 判断应用类型（Native / Docker）→ 用脚手架或 `fnpack create` 生成骨架 → 见 Step 1
2. **Write or review config** → manifest / privilege / resource / entry / wizard / runtime → 读 `references/manifest-and-config.md`
3. **Implement lifecycle scripts or gateway** → 读 `references/package-structure.md` 和 `references/gateway-and-api.md`
4. **Integrate open API / file authorization / page routing** → 读 `references/gateway-and-api.md`
5. **Package, test, sign or publish** → 读 `references/cli-and-publish.md`
6. **Check a specific field, env var or command** → Grep references 中的关键词

## Step 1: Choose application type and access model

- **Native 应用**：Node.js / Python / Go / 二进制服务，用 `fnpack create <appname>`；适合大多数场景
- **Docker 应用**：已容器化或多服务应用，用 `fnpack create <appname> --template docker`；配置 `docker-project` 资源，`cmd/main` 只负责 `status`
- **服务类应用（无桌面入口）**：`--without-ui true`

访问模型选择：

- **统一网关**（推荐给需要登录态、WebSocket、常驻服务）：用 `gatewayPrefix` + `gatewaySocket`，走 `/app/{appname}`，由 fnOS 校验登录态并转发 Header
- **端口服务**（独立服务、不需要 NAS 登录态）：`manifest.service_port` + 入口的 `port`
- 使用统一网关时，`manifest.os_min_version` 国内版需 `1.1.3100`+，且通常不声明 `service_port`

## Step 2: Scaffold the project

优先使用 `scripts/scaffold.py` 生成最小 Native 应用骨架（已内置占位符替换，无需网络）：

```bash
python3 <skill_dir>/scripts/scaffold.py <appname> \
  --output <target-dir> \
  --display-name "<显示名称>" \
  --desc "<应用描述>" \
  --maintainer "<开发者>"
```

也可使用官方工具（需先下载 fnpack）：

```bash
fnpack create <appname>
fnpack create <appname> --template docker
```

脚手架模板位于 `assets/minimal-native/`，包含 manifest、config/privilege、config/resource、app/ui/config、app/www、app/server.py、cmd/main、wizard/install。复制后把 `__APPNAME__` 等占位符替换为实际值。

## Step 3: Write configuration

按 `references/manifest-and-config.md` 逐项配置。关键约束：

- `manifest` 中 `source=thirdparty`、`platform` 按是否含架构相关二进制选择（`all` 仅用于通用包）
- `config/privilege` 默认 `run-as=package`；Root 模式仅用于特权准备任务，长期服务必须降权
- `config/resource` 只声明实际使用的能力：`data-share`、`usr-local-linker`、`docker-project`、`api-scope`
- 使用开放 API 时，`manifest` 必须声明 `micro_app=true`
- 路径一律用 `TRIM_APPDEST`、`TRIM_PKGETC`、`TRIM_PKGVAR` 等环境变量，不要硬编码
- 向导自定义字段用 `wizard_` 前缀，不要用 `TRIM_` 前缀；字段名保持稳定

## Step 4: Implement lifecycle scripts

按 `references/package-structure.md`：

- 实现 `cmd/main` 的 `start` / `stop` / `status`，退出码 `0` 成功或运行中、`1` 失败、`3` 未运行
- 按需实现 install / upgrade / uninstall / config 的 init 和 callback 脚本，保证可重复执行
- 失败时把简短可执行的错误信息写入 `TRIM_TEMP_LOGFILE` 后再非零退出
- 卸载逻辑尊重用户数据；用 `wizard/uninstall` 收集保留/删除选择

## Step 5: Package, test and publish

按 `references/cli-and-publish.md`：

1. 本地调试：`fnpack build --nosign` → 安装到测试设备（应用中心界面或 `appcenter-cli install-fpk`）
2. 验证安装、入口打开、启停状态、数据持久化、用户隔离、日志、卸载行为
3. 正式发布：申请开发者中心账号 → 用 OpenSSL 生成私钥和 CSR → 中心签发证书 → `fnpack cert import` → `fnpack build` 签名打包
4. 上传 `.fpk` 到开发者中心 → 补截图和审核说明 → 提交审核 → 审核通过后执行「发布上线」

**关键红线**：

- `--nosign` 包不能上架；修改内容后必须重新签名打包
- 私钥 `developer.key` 只存本地，绝不提交到代码仓库、放进应用包或上传
- 待发布 ≠ 已上架，必须手动执行发布上线
- 不要通过修改签名包内部文件修复解析失败，应重新打包上传

## Step 6: Integrate open API (when needed)

按 `references/gateway-and-api.md`：

- 前端用 `@trimjs/web-app` 的 `TrimApp`；`isStandaloneWeb=true` 时用 `openAppAuth` 走路由授权，并在回调页解析结果、校验 `state`
- 后端 API 只通过 Unix Socket `/var/run/trim_open_gateway_apiscope.socket` 调用，token 从 `TRIM_API_TOKEN` 每次读取，不持久化、不下发前端
- 只声明实际用到的 Scope
- 用户文件访问优先 `pickUserFile`（自动授权）；固定目录用管理员共享授权 `pickSharedFile`
- 不信任客户端传入的用户 ID；用网关 `X-Trim-Userid` Header 或授权查询确认身份
- 文件路径和记录 ID 必须结合当前用户校验，拒绝 `..` 目录穿越

## Resources

### references/

按需读取，不要一次全部加载：

- `package-structure.md`：安装目录、生命周期脚本、全部环境变量、启停脚本范式
- `manifest-and-config.md`：manifest 全字段、privilege、resource、app/ui/config 入口、wizard、运行时、图标
- `gateway-and-api.md`：统一网关、JS SDK 与后端 API、用户/共享授权、页面路由、安全清单
- `cli-and-publish.md`：fnpack / appcenter-cli 命令、签名流程、上架步骤、文档索引

### scripts/

- `scaffold.py`：从模板生成最小 Native 应用项目，自动替换占位符并设置脚本可执行位

### assets/

- `minimal-native/`：最小 Native 应用项目模板，由 `scaffold.py` 使用
