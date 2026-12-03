# Manifest 与配置文件规范

来源：`docs/core-concepts/manifest`、`privilege`、`resource`、`app-entry`、`wizard`、`runtime`、`icon`。

## manifest

放在应用包根目录，无扩展名。fnOS 用它识别应用、在应用中心展示、检查兼容性、准备运行环境。

### 基础信息

| 字段 | 含义 |
|------|------|
| `appname` | 应用唯一标识 |
| `version` | 应用版本，如 `1.0.0` 或 `2.1.3-beta` |
| `display_name` | 应用中心、设置和 UI 中显示的名称 |
| `desc` | 应用描述，必要时可用 HTML |
| `source` | 应用来源，第三方应用使用 `thirdparty` |

### 平台支持

`platform`：`x86` / `arm` / `all`。仅当应用包不含特定架构二进制时用 `all`。

### 开发者信息

`maintainer`、`maintainer_url`、`distributor`、`distributor_url`（发布者与开发者不同时填写）。

### 兼容范围

- `os_min_version`：支持的最低 fnOS 版本
- `os_max_version`：支持的最高版本，有明确兼容上限时填写

按实际测试过的版本填写，不要声明超出真实支持能力的范围。使用统一网关时国内版一般要求 `os_min_version=1.1.3100`；使用多端口/向导变量/系统时区需 `1.2.1200+`。

### 运行控制

`ctl_stop`：控制应用中心是否显示启动/停止/运行状态。静态页面、配置型应用设 `false`。

### 安装

- `install_type`：空值由用户选择存储位置；`root` 安装到系统分区
- `install_dep_apps`：依赖应用，多个用 `:` 分隔，`>` 声明最低版本，如 `database>2.2.2:cache`

### 桌面集成

- `desktop_uidir`：相对于应用目录的 UI 目录，默认 `ui`
- `desktop_applaunchname`：应用卡片打开的入口 ID，须与 `{desktop_uidir}/config` 中定义的入口一致

### 端口

- `service_port`：应用服务端口
- `checkport`：启动前是否检查端口，默认 `true`

fnOS 1.2.1200+ 支持多个端口（逗号分隔）和向导变量，如：

```ini
service_port=${wizard_http_port},${wizard_https_port}
```

启动前检查全部声明端口，任一被占用则无法启动。不监听固定端口的应用可省略或使用 `checkport=false`。统一网关应用通过 Socket 转发，通常不声明 `service_port`。

### 授权

`disable_authorization_path`：应用设置页是否隐藏授权目录设置。`false`（默认）可配置，`true` 隐藏。仅当应用不需要用户选择文件/目录访问时用 `true`。

### 更新说明

`changelog`：应用更新或应用中心相关界面展示的更新说明，应简洁并面向用户。

### 完整示例

```ini
appname=HelloFnos
version=1.0.0
display_name=Hello fnOS
desc=一个最小的飞牛 fnOS 应用。
source=thirdparty
platform=all
maintainer=Your Name
maintainer_url=https://example.com
os_min_version=1.1.3100
desktop_uidir=ui
desktop_applaunchname=HelloFnos.Application
install_dep_apps=python312
ctl_stop=true
checkport=false
changelog=首个版本
```

## config/privilege（应用权限）

定义应用以哪个用户身份运行，应使用最小权限。大多数应用用专用包用户。

```json
{
  "defaults": { "run-as": "package" },
  "username": "myapp_user",
  "groupname": "myapp_group",
  "join-groups": ["video", "render"]
}
```

- `run-as`：`package`（专用应用用户，默认推荐）或 `root`
- `username` / `groupname`：省略时 fnOS 根据 `manifest.appname` 生成
- `join-groups`：附加用户组，如访问视频设备/GPU 硬件加速用 `["video", "render"]`

Root 模式：

- 普通应用不建议；会放大 Web 逻辑、API、后台任务和第三方依赖的安全风险
- 仅在生命周期脚本需执行特权准备任务时使用
- 长期运行且对外服务的进程应降权：`runuser -u "$TRIM_USERNAME" -- /var/apps/myapp/target/server/myapp`
- 选择前先确认能否用资源声明、附加用户组、用户授权或更窄的服务设计达成

权限建议：默认 `run-as=package`；避免长期/面向用户的进程用 Root；仅在业务流程需要时请求文件访问；应用数据默认保存在应用目录内；将文件路径、请求参数和用户 ID 都视为不可信输入。

## config/resource（应用资源）

只声明实际使用的能力。

### 共享数据目录 data-share

```json
{
  "data-share": {
    "shares": [
      { "name": "myapp/documents" },
      { "name": "myapp/backups", "permission": {
        "rw": ["other_app_user"],
        "ro": ["report_reader"]
      }}
    ]
  }
}
```

- 安装时自动创建，使用 **Windows ACL** 权限模型而非 POSIX ACL
- 通过 `TRIM_DATA_SHARE_PATHS` 或 `/var/apps/myapp/share/documents` 软链访问
- 建议以应用名作顶级目录（`myapp/documents`）避免命名冲突
- `permission` 仅在需要授权其他用户/应用访问时配置；`rw` 读写，`ro` 只读

### 系统链接 usr-local-linker

```json
{
  "usr-local-linker": {
    "bin": ["bin/myapp-cli"],
    "lib": ["lib/mylib.so"],
    "etc": ["etc/myapp.conf"]
  }
}
```

分别链接到 `/usr/local/bin`、`/usr/local/lib`、`/usr/local/etc`。避免 `cli`、`server`、`tool` 等通用名，用带应用标识的命令名。

### Docker 项目 docker-project

```json
{
  "docker-project": {
    "projects": [{ "name": "myapp-stack", "path": "docker" }]
  }
}
```

`path` 相对于 `app/` 目录，该目录应含 `docker-compose.yaml`。适合多服务、依赖数据库/缓存、需要受控运行环境的应用。

### 开放 API Scope

```json
{
  "api-scope": ["trim.file.userAccess", "trim.file.userAcl"]
}
```

只声明实际使用的 Scope。详见 `gateway-and-api.md`。

## app/ui/config（应用入口）

入口定义用户如何打开应用，位于 `{desktop_uidir}/config`。入口 ID 应稳定并用 `appname` 作前缀（如 `myapp.main`）。多入口时用 `desktop_applaunchname` 指定应用卡片打开的入口。

端口服务入口示例：

```json
{
  ".url": {
    "myapp.main": {
      "title": "My App",
      "icon": "images/icon_{0}.png",
      "type": "iframe",
      "protocol": "http",
      "port": "8080",
      "url": "/",
      "allUsers": true
    }
  }
}
```

统一网关入口示例（`protocol` 和 `port` 会被忽略）：

```json
{
  ".url": {
    "myapp.main": {
      "title": "My App",
      "icon": "images/icon_{0}.png",
      "type": "iframe",
      "protocol": "",
      "gatewayPrefix": "/app/myapp",
      "gatewaySocket": "app.sock",
      "url": "/app/myapp",
      "allUsers": true
    }
  }
}
```

字段：

| 字段 | 说明 |
|------|------|
| `title` | 用户看到的入口名称 |
| `icon` | 相对 UI 目录的图标路径，`{0}` 表示尺寸占位如 `images/icon_{0}.png` |
| `type` | `iframe`（fnOS 桌面窗口内打开）/ `url`（浏览器标签或外部 Web 视图） |
| `protocol` | `http`、`https` 或空字符串交给系统自适应；网关入口忽略 |
| `port` | 服务端口，可用 `${wizard_port}`；网关入口忽略 |
| `url` | 打开路径，可用 `${wizard_path}` |
| `allUsers` | 是否对所有用户可见 |
| `fileTypes` | 文件打开方式支持的扩展名 |
| `noDisplay` | 桌面隐藏入口但保留文件操作入口 |
| `control.accessPerm` | `editable` / `readonly` / `hidden` |
| `feature.app` | 飞牛 App 1.36.0+ 的 WebUI 容器样式，仅 App 端生效 |

`feature.app` 字段：`navigationStyle`（`default`/`custom`）、`navigationBarTextStyle`（`auto`/`black`/`white`）、`navigationBarBackgroundColor`、`statusBarStyle`（`default`/`hidden`）、`backgroundColor`、`pageOrientation`（`auto`/`portrait`/`landscape`）、`desktopMode`（`auto`/`true`/`false`）、`hideCopyLink`。颜色为 6 位十六进制不带 `#`。

仅管理员可见：同时设 `allUsers=false` 与 `control.accessPerm=readonly`。

注册文件打开方式：设置 `fileTypes` 和 `noDisplay=true`；fnOS 会在 URL 后追加 `path` 查询参数。若同时声明 `trim.file.userAccess`，系统会自动完成对该文件的个人授权。始终将文件路径视为用户输入并验证权限。

## wizard（用户向导）

仅在无法安全自动检测或默认处理时才使用。四种文件：`wizard/install`、`wizard/upgrade`、`wizard/uninstall`、`wizard/config`。收集值作为同名环境变量。

每个文件是步骤组成的 JSON 数组：

```json
[
  {
    "stepTitle": "Setup",
    "items": [
      {
        "type": "text",
        "field": "wizard_username",
        "label": "Username",
        "initValue": "admin",
        "rules": [{ "required": true, "message": "Enter a username" }]
      },
      {
        "type": "select",
        "field": "wizard_database_type",
        "label": "Database",
        "initValue": "sqlite",
        "options": [
          { "label": "SQLite", "value": "sqlite" },
          { "label": "PostgreSQL", "value": "postgresql" }
        ]
      },
      { "type": "tips", "helpText": "Review the configuration before continuing." }
    ]
  }
]
```

字段类型：`text`、`password`（密钥/令牌）、`radio`、`checkbox`、`select`、`switch`、`tips`（只读提示）。

校验规则 `rules`：`required`、`min`、`max`、`len`、`pattern`（正则）。

命名：稳定、建议 `wizard_` 前缀、不要用 `TRIM_` 前缀（系统保留）、兼容已发布版本的字段名。脚本中按字符串处理并再次校验，密钥不写日志。

## 运行时环境

在 `manifest.install_dep_apps` 声明运行时包，脚本中先把 bin 加入 PATH：

| 运行时 | 声明 | PATH |
|--------|------|------|
| Python | `python312` | `/var/apps/python312/target/bin` |
| Node.js | `nodejs_v22` | `/var/apps/nodejs_v22/target/bin` |
| Java | `java-21-openjdk` | `/var/apps/java-21-openjdk/target/bin` |

```bash
export PATH=/var/apps/nodejs_v22/target/bin:$PATH
node -v
```

应用自身依赖保存在应用目录或虚拟环境中；在干净设备上测试包以确认依赖可正确安装。

## 图标

包根目录需 `ICON.PNG` 和 `ICON_256.PNG`；UI 目录内用 `images/icon_64.png`、`images/icon_256.png` 等，配置中用 `icon_{0}.png` 占位让系统按尺寸选择。
