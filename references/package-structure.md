# 应用包结构、生命周期与环境变量

来源：飞牛应用开放平台 `docs/core-concepts/framework`、`docs/core-concepts/environment-variables`。

## 安装后的目录结构

应用安装后，飞牛 fnOS 在 `/var/apps/{appname}` 创建目录：

```text
/var/apps/{appname}
├── cmd/
│   ├── install_init
│   ├── install_callback
│   ├── main
│   ├── upgrade_init
│   ├── upgrade_callback
│   ├── uninstall_init
│   ├── uninstall_callback
│   ├── config_init
│   └── config_callback
├── config/
│   ├── privilege
│   └── resource
├── manifest
├── ICON.PNG
├── ICON_256.PNG
├── target -> /vol{n}/@appcenter/{appname}
├── etc    -> /vol{n}/@appconf/{appname}
├── var    -> /vol{n}/@appdata/{appname}
├── tmp    -> /vol{n}/@apptemp/{appname}
├── home   -> /vol{n}/@apphome/{appname}
├── meta
├── shares/
└── wizard/
    ├── install
    ├── upgrade
    ├── uninstall
    └── config
```

关键目录职责：

- `target`：已安装的应用文件与运行资源
- `etc`：应用配置
- `var`：应用重启后需保留的运行数据
- `tmp`：临时文件
- `home`：应用用户数据
- `shares`：`config/resource` 中声明的共享目录
- `cmd`：生命周期脚本
- `wizard`：安装/升级/卸载/配置时的用户表单

**必须使用环境变量定位路径，不要硬编码 `/var/apps/...`。**

## 生命周期脚本

fnOS 在安装、启动、更新、配置变更和卸载过程中调用 `cmd/` 下的脚本。脚本应尽量具备可重复执行能力，因为安装、升级和配置流程都可能被重新执行。

| 脚本 | 作用 |
|------|------|
| `install_init` | 安装文件应用前执行 |
| `install_callback` | 安装文件应用后执行 |
| `main` | 处理 `start`、`stop`、`status` |
| `upgrade_init` | 升级前执行 |
| `upgrade_callback` | 升级后执行 |
| `uninstall_init` | 卸载前执行 |
| `uninstall_callback` | 卸载清理后执行 |
| `config_init` | 配置变更应用前执行 |
| `config_callback` | 配置变更应用后执行 |

- 升级流程适合处理数据迁移、配置迁移、兼容性检查；应用运行时 fnOS 可能先停止再重启。
- 卸载逻辑必须尊重用户数据；需要用户选择保留/删除时，用 `wizard/uninstall` 收集选择。
- 配置流程用于配置变更时更新文件、重启服务或通知进程。

### cmd/main 标准模板

```bash
#!/bin/bash

case "$1" in
  start)
    # Start the application service.
    exit 0
    ;;

  stop)
    # Stop the application service.
    exit 0
    ;;

  status)
    # Return 0 when running, 3 when not running.
    exit 0
    ;;

  *)
    exit 1
    ;;
esac
```

退出码约定：

- `0`：成功；在 `status` 中表示正在运行
- `1`：失败
- `3`：在 `status` 中表示未运行

静态应用可在 `manifest` 设置 `ctl_stop=false` 隐藏运行控制。

### 用户可见错误

生命周期脚本可在返回失败码前，把清晰错误信息写入 `TRIM_TEMP_LOGFILE`：

```bash
if [ ! -f "$TRIM_PKGETC/config.conf" ]; then
  echo "Missing configuration file." > "$TRIM_TEMP_LOGFILE"
  exit 1
fi
```

信息应简短且可执行，会展示在安装、启动、升级或配置流程中。

### 带 PID 管理的启停脚本范式

```bash
#!/bin/bash
LOG_FILE="${TRIM_PKGVAR}/app.log"
PID_FILE="${TRIM_PKGVAR}/app.pid"
export PATH=/var/apps/nodejs_v22/target/bin:$PATH
APP_DIR="${TRIM_APPDEST}/server"
SOCKET_PATH="${TRIM_APPDEST}/app.sock"

log_msg() { echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$LOG_FILE"; }
check_process() { kill -0 "$1" 2>/dev/null; }

status_app() {
  if [ -f "$PID_FILE" ]; then
    local pid; pid="$(head -n 1 "$PID_FILE" | tr -d '[:space:]')"
    if [ -n "$pid" ] && check_process "$pid"; then return 0; fi
    rm -f "$PID_FILE"
  fi
  return 1
}

start_app() {
  if status_app; then return 0; fi
  log_msg "Starting app..."
  cd "$APP_DIR" || exit 1
  SOCKET_PATH="$SOCKET_PATH" node server.js >> "$LOG_FILE" 2>&1 &
  echo "$!" > "$PID_FILE"
}

stop_app() {
  log_msg "Stopping app..."
  if [ ! -f "$PID_FILE" ]; then rm -f "$SOCKET_PATH"; return 0; fi
  local pid; pid="$(head -n 1 "$PID_FILE" | tr -d '[:space:]')"
  if [ -z "$pid" ] || ! check_process "$pid"; then
    rm -f "$PID_FILE" "$SOCKET_PATH"; return 0
  fi
  kill -TERM "$pid" 2>> "$LOG_FILE" || true
  local count=0
  while check_process "$pid" && [ "$count" -lt 10 ]; do
    sleep 1; count=$((count + 1))
  done
  if check_process "$pid"; then kill -KILL "$pid" 2>> "$LOG_FILE" || true; fi
  rm -f "$PID_FILE" "$SOCKET_PATH"
}

case "$1" in
  start) start_app ;;
  stop) stop_app ;;
  status) if status_app; then exit 0; fi; exit 3 ;;
  *) echo "Unknown command: $1" > "$TRIM_TEMP_LOGFILE"; exit 1 ;;
esac
```

## 环境变量

来源：manifest 字段、安装/配置/升级向导、系统运行上下文、应用资源和权限设置。

### 应用信息

| 变量 | 含义 |
|------|------|
| `TRIM_APPNAME` | 来自 `manifest.appname` 的应用名称 |
| `TRIM_APPVER` | 当前应用版本 |
| `TRIM_OLD_APPVER` | 升级过程中的旧版本 |
| `TRIM_APP_STATUS` | 当前操作：`INSTALL`、`START`、`UPGRADE`、`UNINSTALL`、`STOP`、`CONFIG` |

### 应用路径

| 变量 | 含义 |
|------|------|
| `TRIM_APPDEST` | 已安装的 `target` 目录 |
| `TRIM_PKGETC` | 应用配置目录 |
| `TRIM_PKGVAR` | 运行时数据目录 |
| `TRIM_PKGTMP` | 临时目录 |
| `TRIM_PKGHOME` | 应用用户数据目录 |
| `TRIM_PKGMETA` | 元数据目录 |
| `TRIM_APPDEST_VOL` | 应用安装所在存储空间路径 |

### 用户和权限上下文

| 变量 | 含义 |
|------|------|
| `TRIM_USERNAME` | 专用应用用户 |
| `TRIM_GROUPNAME` | 专用应用用户组 |
| `TRIM_UID` / `TRIM_GID` | 应用用户 ID / 组 ID |
| `TRIM_RUN_USERNAME` / `TRIM_RUN_GROUPNAME` | 当前脚本执行用户 / 组 |
| `TRIM_RUN_UID` / `TRIM_RUN_GID` | 当前脚本执行 UID / GID |

`TRIM_USERNAME` 是应用用户；`TRIM_RUN_USERNAME` 是当前脚本执行用户，特权操作中可能不同。

### 网络和资源

| 变量 | 含义 |
|------|------|
| `TRIM_SERVICE_PORT` | `manifest.service_port` 声明的服务端口 |
| `TRIM_DATA_SHARE_PATHS` | `config/resource` 声明的数据共享路径，多个用 `:` 分隔 |
| `TRIM_DATA_ACCESSIBLE_PATHS` | 用户授权的可访问路径，多个用 `:` 分隔 |
| `TRIM_API_TOKEN` | 调用开放 API 的认证 token |

共享数据目录也可通过 `/var/apps/myapp/share/` 下的软链访问。使用路径前仍应验证文件权限。

### 日志和临时文件

| 变量 | 含义 |
|------|------|
| `TRIM_TEMP_LOGFILE` | 输出用户可见错误信息的临时日志文件 |
| `TRIM_TEMP_UPGRADE_FOLDER` | 升级过程临时目录 |
| `TRIM_PKGINST_TEMP_DIR` | 安装时临时解压目录 |
| `TRIM_TEMP_TPKFILE` | 应用包解压目录 |

### 系统上下文

| 变量 | 含义 |
|------|------|
| `TRIM_SYS_VERSION` | 完整系统版本 |
| `TRIM_SYS_VERSION_MAJOR` / `_MINOR` / `_BUILD` | 主版本 / 次版本 / 构建号 |
| `TRIM_SYS_ARCH` | 系统 CPU 架构 |
| `TRIM_KERNEL_VERSION` | 内核版本 |
| `TRIM_SYS_MACHINE_ID` | 设备唯一标识 |
| `TRIM_SYS_LANGUAGE` | 系统语言 |
| `TRIM_SYS_TIMEZONE` | 系统时区，例如 `Asia/Shanghai`；Docker Compose 可用 `${TRIM_SYS_TIMEZONE}`，需 fnOS 1.2.1200+ |

### 向导变量

向导中收集的值变成同名环境变量，**不使用 `TRIM_` 前缀**。例如字段 `db_port` 变成环境变量 `db_port`。自定义字段建议 `wizard_` 前缀。

### 使用建议

- Shell 脚本中引用变量时加引号
- 使用路径变量前先检查目录是否存在
- 将向导值和来自请求的值视为不可信输入
- 生命周期脚本失败时写入 `TRIM_TEMP_LOGFILE` 后再非零退出
