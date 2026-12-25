# fnos-app-development

**An Agent Skill for building apps for Feiniu NAS (fnOS).** Scaffold native apps, configure manifests and permissions, implement lifecycle scripts, build `.fpk` packages, test locally, and follow the official signing and App Center submission workflow.

[Skill instructions](SKILL.md) · [Official fnOS developer docs](https://developer.fnnas.com/) · [Scaffold script](scripts/scaffold.py)

To use it with an agent that supports `SKILL.md`, copy the complete skill folder (including `references/`, `scripts/`, and `assets/`) into the agent's configured skills directory. Ask the agent to read the skill and scaffold an fnOS app. The specific installation location depends on the agent.

飞牛 fnOS 应用开发 Skill。基于飞牛应用开放平台官方文档（developer.fnnas.com），提供从项目骨架、配置规范、生命周期脚本，到打包、本地测试、签名与上架的完整工作流。

## 元数据

| 字段 | 值 |
|------|-----|
| `name` | `fnos-app-development` |
| `description` | 用于飞牛 fnOS 应用的构建、打包、测试、签名与上架，涵盖 .fpk 包、fnpack / appcenter-cli 命令、manifest、权限与资源配置、生命周期脚本、统一网关、开放 API（JS SDK / 后端 API）、应用签名与应用中心提交。 |
| `agent_created` | `true` |

description 采用第三人称描述（"This skill should be used when..."），符合 skill-creator 对元数据语气的要求：明确说明做什么（what）与何时使用（when）。

## 触发场景

出现以下任一情况时自动触发：

- 开发飞牛 fnOS 应用（飞牛应用 / fnOS 应用开发）
- `.fpk` 打包、`fnpack`、`appcenter-cli` 命令
- 编写 `manifest`、`config/privilege`、`config/resource`、入口与向导配置
- 实现生命周期脚本、统一网关
- 接入开放 API（文件授权、页面路由、平台配置）
- 应用签名、应用中心上架

## 目录结构

```text
fnos-app-development/
├── SKILL.md                          # 主文档：工作流决策树 + 六步流程
├── README.md                         # 本文件：人类可读说明与元数据
├── references/
│   ├── package-structure.md          # 安装目录、生命周期脚本、全部环境变量
│   ├── manifest-and-config.md        # manifest、权限、资源、入口、向导、运行时
│   ├── gateway-and-api.md            # 统一网关、JS SDK / 后端 API、授权、页面路由
│   └── cli-and-publish.md            # fnpack / appcenter-cli、签名、上架
├── scripts/
│   └── scaffold.py                   # 从模板生成最小 Native 应用骨架
└── assets/
    └── minimal-native/               # 最小应用项目模板
```

## 使用方式

生成最小应用骨架：

```bash
python3 <skill_dir>/scripts/scaffold.py <appname> \
  --output <target-dir> \
  --display-name "<显示名称>" \
  --desc "<应用描述>" \
  --maintainer "<开发者>"
```

开发过程中按需查阅 `references/`，无需一次性加载全部参考文档。完整工作流见 `SKILL.md`。

## 数据来源与更新

- 官方文档索引：`https://developer.fnnas.com/llms.txt`
- 完整文档：`https://developer.fnnas.com/llms-full.txt`
- `references/` 为提炼后的速查，遇细节冲突以官方文档为准
