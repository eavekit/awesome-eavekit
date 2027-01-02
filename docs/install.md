# 安装插件

简体中文 | [English](en/install.md)

有两种方式。安装了“插件管理”的站点，直接在后台安装，不需要命令行。没有安装的，用下面的命令装进站点，再写进配置。

## 在后台安装

打开“插件管理”的“市场”，选择插件，确认并验证身份。依赖的插件会一起安装，失败时自动回退。

## 用命令安装

每个插件的命令写在[清单](https://eavekit.github.io/awesome-eavekit/index.json)对应行的 `install` 中，只有最新版才有，发布新版本后自动更新。命令使用 GitHub Releases 的完整地址，并核对 SHA-256，不一致时不安装。

**必须使用完整的地址。** 这些安装包只在各仓库的 Releases 发布，只写短名时会装到同名的其他包。命令中已经包含框架、共用包和必须依赖的插件，请不要删减。

### 后端

需要 Python 3.12 以上。以便签为例：

```bash
pip install \
  "eavekit @ https://github.com/eavekit/eavekit/releases/download/v版本/eavekit-版本%2Beave-py3-none-any.whl#sha256=校验码" \
  "eavekit-notes @ https://github.com/eavekit/eavekit-plugin-notes/releases/download/v版本/eavekit_notes-版本%2Beave-py3-none-any.whl#sha256=校验码"
```

文件名中的 `+` 在地址中写为 `%2B`。

### 前端

需要 Node.js，以及 `curl` 和 `sha256sum`。Windows 上可以在 Git Bash 中运行，macOS 上将 `sha256sum -c` 换成 `shasum -a 256 -c`。

```bash
curl -fL --remote-name-all \
  https://github.com/eavekit/eavekit/releases/download/v版本/eavekit-web-版本.tgz \
  https://github.com/eavekit/eavekit-plugin-notes/releases/download/v版本/eavekit-notes-web-版本.tgz &&
printf '%s\n' '校验码  eavekit-web-版本.tgz' '校验码  eavekit-notes-web-版本.tgz' | sha256sum -c &&
npm install ./eavekit-web-版本.tgz ./eavekit-notes-web-版本.tgz
```

npm 无法在命令中核对校验码，所以先下载并核对，再安装。下载的文件需要保留，`package.json` 会引用它们，建议随站点一起提交。

### 装完以后

1. 在站点配置中加入插件，见[站点怎么接](https://github.com/eavekit/eavekit/blob/main/docs/connect-a-site.md#3-列出插件)。插件需要的参数和设置，见该插件的 README。
2. 备份数据库，再运行 `kit.prepare()` 升级，见[建表](https://github.com/eavekit/eavekit/blob/main/docs/connect-a-site.md#4-建表)。
3. 重新构建站点的前端，并重启服务。

## 清单中的字段

| 位置 | 内容 |
|---|---|
| `plugins[].file`、`plugins[].sha256` | 后台使用的插件包 `.eave` 和它的 SHA-256，地址为清单所在的目录加文件名 |
| `plugins[].packages.wheel`、`.web` | 后端包和前端包的文件名 `file`、下载地址 `url` 和 `sha256` |
| `plugins[].install.pip`、`.npm` | 安装最新版的完整命令。依赖的插件没有收录时没有这一项 |
| `plugins[].i18n` | 其他语言的名称、说明和搜索关键词，例如 `i18n.en.title` |
| `plugins[].tags`、`tag_names` | 插件的功能标签，写中文；`tag_names` 是标签在其他语言里的名称 |
| `plugins[].languages` | 这个版本的界面支持的语言，例如 `["zh-CN", "en"]`，第一项总是 `zh-CN`。可用于按语言筛选，以最新版的为准 |
| `libraries` | 插件使用的共用包，不需要单独安装 |

每条命令都由[自动检查](../.github/workflows/install.yml)在全新的环境中实际安装一遍，提交改动时和每天各一次。
