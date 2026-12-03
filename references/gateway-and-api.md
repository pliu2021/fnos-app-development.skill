# 统一网关与开放 API

来源：`docs/core-concepts/gateway-registration`、`api/calling`、`api/authorization/*`、`api/page/*`、`api/platform-config`、`api/error-codes`。

## 统一网关

为应用提供 fnOS 访问域名下的稳定系统 URL。请求先由 fnOS 校验，再转发到应用本地 Unix Socket。适合常驻服务、WebSocket、需要复用系统域名并接入 NAS 登录态的场景。

| 能力 | 端口服务 | 统一网关 |
|------|---------|---------|
| 简单静态页面 | 支持 | 适合 |
| 常驻服务 | 适合 | 适合 |
| WebSocket | 支持 | 适合 |
| NAS 登录态 | 不接入 | 转发前校验并提供用户 Header |
| 访问地址 | 应用独立端口 | `/app/{appname}` |

工作方式：

1. 应用通过 `gatewayPrefix` 注册公开路径
2. 应用服务监听 `gatewaySocket` 声明的 Unix Socket
3. 用户打开网关路径（如 `/app/myapp`）
4. fnOS 校验用户会话
5. fnOS 转发请求到 `/var/apps/myapp/target/app.sock`
6. 应用按需读取网关转发的用户 Header

入口配置（`app/ui/config`）：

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

字段规则：

- `gatewayPrefix`：用 `/app/{appname}` 或 `/app/{appname}/{customPath}`；路径跨版本稳定；用简单 URL 安全名称，避免点号
- `gatewaySocket`：只写文件名如 `app.sock`；Socket 放在已安装应用的 `target` 目录；脚本中用 `${TRIM_APPDEST}` 定位
- `protocol` 和 `port` 被网关忽略

Docker 应用也可用网关：把 `${TRIM_APPDEST}` 挂载进容器，让容器服务在该目录创建 Socket；HTTP/WebSocket 路由保持在 `gatewayPrefix` 下。

### 会话校验与用户 Header

网关校验登录态，但不负责业务权限。认证通过后转发：

| Header | 说明 | 示例 |
|--------|------|------|
| `X-Trim-Userid` | 当前用户 UID | `1000` |
| `X-Trim-Isadmin` | 是否管理员 | `true`/`false` |
| `X-Trim-Username` | 当前用户名 | `admin` |

```js
function getGatewayUser(req) {
  return {
    uid: req.headers["x-trim-userid"],
    isAdmin: req.headers["x-trim-isadmin"] === "true",
    username: req.headers["x-trim-username"]
  };
}
```

应用仍须执行自己的业务鉴权：用户只能访问自己的数据；管理接口需管理员身份；高风险操作需明确权限检查；文件路径和记录 ID 需结合当前用户校验。不要信任客户端传入的用户 ID。

### WebSocket

可复用同一网关前缀和 Socket，建议放稳定子路径如 `/app/myapp/ws`。连接建立时同样获得身份上下文，应把连接绑定到 `X-Trim-Userid`；不要信任消息中客户端发送的用户 ID。

```js
const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
const wsUrl = `${wsProtocol}//${window.location.host}/app/myapp/ws`;
const socket = new WebSocket(wsUrl);
```

### 网关安全要求

- 标准化请求路径，拒绝 `..` 目录穿越，只从预期目录提供文件
- 不暴露密钥、数据库、配置文件或私有日志
- OAuth 回调等公开路径保持窄而明确，只开放所需 HTTP 方法和数据

## 开放 API 调用约定

两类接口：前端 JS SDK（应用页面中调用，用于授权、文件管理器、应用设置、平台配置、主题/语言监听）和后端 API（应用服务端调用，查询授权路径、检查文件权限、读取平台配置）。

### API Scope

应用包 `config/resource` 中声明：

```json
{
  "api-scope": ["trim.file.sharedAccess", "trim.file.userAccess"]
}
```

| 能力 | Scope |
|------|-------|
| 应用共享授权管理 | `trim.file.sharedAccess` |
| 用户授权管理 | `trim.file.userAccess` |
| 文件权限检查 | `trim.file.userAcl` |
| 路径转换 | `trim.file.path` |
| 平台配置读取 | `trim.system.getPlatformConfig` |

只声明实际用到的 Scope。声明只是前提，实际可访问目录仍取决于用户授权、管理员设置和 token 校验。

### 前端 JS SDK

调用 JS SDK 前必须在 `manifest` 声明 `micro_app=true`，否则页面不按微应用环境加载。

```bash
npm install @trimjs/web-app
```

```js
import { TrimApp } from '@trimjs/web-app';
const sdk = new TrimApp();
const config = await sdk.getPlatformConfig();
```

环境判断：

| 属性 | 说明 |
|------|------|
| `isWeb` | 是否 Web 环境；移动端 App 内嵌页面通常 `false` |
| `isStandaloneWeb` | 是否独立浏览器页面；为 `true` 时没有宿主环境 |

- 文件选择/授权：`isStandaloneWeb` 为 `false` 时直接调 `pickSharedFile`、`pickUserFile`；为 `true` 时用 `openAppAuth` 走路由授权，`redirectUri` 接收结果
- `$on` 监听主题/语言变化仅支持 `sdk.isWeb === true && sdk.isStandaloneWeb === false`
- 路由授权建议结合统一网关，保证应用页、授权页、回调页同域

授权回调处理：用 `parseAppAuthCallback` 解析 URL，校验 `state`，通过 `window.opener.postMessage` 通知原页面并 `window.close()`；原页面监听 `message` 时校验 `event.origin`。移动端 `_blank` 可能不稳定，应保留"刷新授权状态"按钮；`openAppAuth` 必须由用户点击触发。

### 后端 API

统一 `POST /api/v1/trimapp`，**只能由应用服务端通过 Unix Socket `/var/run/trim_open_gateway_apiscope.socket` 调用**。不要在前端调用，不要暴露 token。

```bash
curl --unix-socket /var/run/trim_open_gateway_apiscope.socket \
  -X POST http://localhost/api/v1/trimapp \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <token>' \
  -d '{"reqId":"1","req":"trim.system.getPlatformConfig","appName":"your-app","data":{}}'
```

请求结构：`reqId`（可选，原样返回）、`req`（能力标识，必填）、`appName`（必填）、`data`（可选参数对象）。

响应结构：`reqId`、`code`（`0` 成功）、`msg`、`data`。

token 由系统在调用脚本时注入 `TRIM_API_TOKEN`。每次调用从当前进程环境变量读取，不要持久化到数据库/文件/配置，也不要写进前端代码或静态文件。授权头为 `Authorization: Bearer <token>`。

```js
const token = process.env.TRIM_API_TOKEN;
const result = await request({
  socketPath: '/var/run/trim_open_gateway_apiscope.socket',
  path: '/api/v1/trimapp',
  method: 'POST',
  headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
  body: { reqId: String(Date.now()), req: 'trim.system.getPlatformConfig', appName: 'your-app', data: {} }
});
```

## 授权与文件能力

两类授权，系统版本要求 1.2.0401+、App 版本 1.34.0+。

### 用户个人授权（trim.file.userAccess）

按用户提供不同内容时使用，建议结合统一网关用当前用户 uid 查询。

| 接口 | 类型 | 说明 |
|------|------|------|
| `pickUserFile` | JS SDK | 选择目录（`directory:true`）或文件，自动授权 |
| `authorizeUserFile` | JS SDK | 按已知路径重新申请授权 |
| `trim.file.getUserAccessibleFolders` | 后端 API | 查询当前用户已授权目录，`data: { uid }` |
| `trim.file.delUserAccessibleFolder` | 后端 API | 删除授权目录，`data: { uid, path }` |

```js
const result = await sdk.pickUserFile({
  directory: true,
  title: '选择授权目录',
  okText: '确认授权',
  sidebarGroup: ['myFiles', 'otherShare', 'favorites']
});
if (result?.data?.length) useAuthorizedFolders(result.data);
```

```js
await sdk.openAppAuth('pickUserFile', {
  appName: 'your-app',
  directory: true,
  redirectUri: '/app/your-app/callback.html',
  state: createAuthState()
}, { target: '_blank', features: 'width=750,height=630' });
```

类型定义：

```ts
interface FilePickerParams {
  multiple?: boolean; directory?: boolean; accept?: string[];
  sidebarGroup?: SidebarGroup[]; title?: string; okText?: string;
  creatable?: boolean; disabledPaths?: string[];
}
type SidebarGroup = 'myFiles' | 'otherShare' | 'external' | 'remote' | 'favorites' | 'team';
type AppBridgeResponse<T> = { code: number; msg: string; data: T };
```

注意：目录授权只支持单选（即使传 `multiple`）；文件授权不会进入 `getUserAccessibleFolders` 列表，直接用返回路径；`sidebarGroup` 控制选择器左侧分组与顺序。

### 应用共享授权（trim.file.sharedAccess）

应用只需一批固定目录、不按用户区分时使用，由**管理员**操作，只支持目录授权。普通用户调用会失败：宿主内直调返回 `code:1` 和 `msg:"仅管理员可进行此操作"`；路由回调返回 `status:"error"` 和 `error:"access_denied"`。

| 接口 | 类型 | 说明 |
|------|------|------|
| `pickSharedFile` | JS SDK | 打开目录选择器让管理员授权 |
| `authorizeSharedFile` | JS SDK | 按已知目录重新申请授权 |
| `trim.file.getSharedAccessibleFolders` | 后端 API | 查询已授权目录，`data: {}` |
| `trim.file.delSharedAccessibleFolder` | 后端 API | 删除授权目录，`data: { path }` |

`SharedFilePickerParams`：`title`、`okText`、`sidebarGroup`、`creatable`、`disabledPaths`。

## 页面路由（JS SDK，无 Scope 要求）

| 方法 | 说明 |
|------|------|
| `openFile(path)` | 用宿主方式打开指定文件 |
| `showFileDetails(paths, options?)` | 打开文件详情页（元数据、权限调整） |
| `openFileManager(path)` | 打开文件管理器并定位路径 |
| `openAppSetting()` | 打开当前应用设置页 |
| `openURL(url, target?, features?)` | 打开外部地址；Web 宿主遵循 `window.open`，移动 WebView 打开系统浏览器 |

打开文件/管理器/详情前，应用应确保路径来自授权范围并检查权限；页面路由不替应用完成授权或权限判断。

## 平台配置

- 前端：`sdk.getPlatformConfig()` 读取宿主语言、主题、系统版本和格式配置
- 后端：`req: "trim.system.getPlatformConfig"`，Scope `trim.system.getPlatformConfig`

## 错误码

常见错误码和处理建议见官方文档 `api/error-codes`。业务码 `0` 表示成功；授权类失败常见 `code:1`（仅管理员）、`status:"error"` + `error:"access_denied"`。

## 关键安全清单

- 只声明实际用到的 Scope，不写满
- JS SDK 必须 `micro_app=true`
- 后端 API 只走 Unix Socket，token 每次从环境变量读取、不持久化、不下发前端
- 不信任客户端传入的用户 ID，用网关 Header 或授权查询确认身份
- 文件路径和记录 ID 结合当前用户校验，拒绝目录穿越
