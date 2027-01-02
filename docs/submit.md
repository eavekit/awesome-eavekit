# 投稿说明

简体中文 | [English](en/submit.md)

适用于其他开发者编写的屋檐插件。

**目前只接受登记。** 登记的插件不会进入官方更新源，也不会出现在后台的“市场”中。开放收录时会更新本页。

收录后，插件会标注“已审核”，表示收录时按本页的标准检查过，不担保没有问题。仅登记的插件不标注。安装前仍需自行判断是否信任作者。

## 提交方法

1. 在自己的公开仓库中发布一个正式版本，包含安装包和 `SHA256SUMS`。可以从[插件模板](https://github.com/eavekit/eavekit-plugin-template)开始。
2. 复制本仓库，在 [submitted.toml](../submitted.toml) 末尾添加一项，格式见文件开头的示例。一次只提交一个插件。
3. 提交 PR，写明插件的用途和测试过的框架版本。

提交 PR 的 GitHub 账号，必须是所填的作者之一，或源码仓库的所有者。仓库属于组织时，提交者需要是该组织的公开成员，或在仓库中写明由其维护。

## 需要提供的内容

| 字段 | 内容 |
|---|---|
| `repo`、`id` | 公开的源码仓库和它的 GitHub 编号，用 `gh api repos/组织/仓库 --jq .id` 查看 |
| `authors` | 作者的 GitHub 用户名，可以有多个 |
| `title`、`about` | 名称和一句话用途 |
| `license` | 许可证的 SPDX 名称，仓库中要有许可证全文 |
| `permissions` | 插件声明的全部权限，以及各自用来做什么 |
| `data` | 保存哪些数据、存放在哪里。涉及个人信息的要单独说明 |
| `network` | 会连接的外部地址和原因，不连接时写 `[]` |
| `version`、`commit` | 一个固定的版本和对应的完整提交号，不接受分支名 |
| `wheel`、`web` | 安装包的 SHA-256，没有前端时不写 `web` |

插件名不能与已有的插件相同，名称和图标不能让人误认为是其他项目的作品。

## 审核内容

- 安装包与所填提交的源码一致，能够重新打包核对。
- 源码可以阅读，没有混淆的代码，也不会在运行时下载并执行代码。
- 权限、保存的数据和外部连接与说明一致，没有多余的权限。
- 正确检查登录和权限，不记录密码、密钥等敏感内容。
- 依赖来源清楚，没有已知的严重漏洞。
- 可以安装、停用、卸载和升级，不影响其他插件。
- 许可证允许分发。

审核由维护者人工完成，没有固定时限，也可能不通过。

## 新版本

每个新版本都要重新提交 PR，更新版本、提交号和 SHA-256，并重新审核。不会自动收录新版本。

## 下架

出现以下情况时移除登记：

- 发现恶意代码，或有严重漏洞且没有及时修复。
- 已登记版本的文件或标签被替换。
- 实际行为与说明不符，或隐瞒了权限、数据和外部连接。
- 仓库被删除、转为私有、转让或更换作者后没有重新提交。
- 侵犯他人的权利，或作者要求移除。

发现问题时，请在本仓库提交 Issue。涉及尚未公开的漏洞时，不要写出细节，只说明需要私下联系。

## 不投稿也能被官网展示

[官网插件页](https://www.muyangplus.top/projects/eavekit/plugins/)已上线，目前只展示已收录的插件。之后会展示带有 `eavekit-plugin` 标签的公开仓库，不需要提交 PR，可以提前准备：

1. 在 GitHub 仓库的“About”中添加主题 `eavekit-plugin`。
2. 在默认分支的根目录放一个 `eavekit-plugin.json`：

```json
{
  "format": 1,
  "name": "example",
  "title": "示例",
  "about": "一句话说明用途",
  "authors": ["someone"],
  "repository": "https://github.com/someone/eavekit-plugin-example",
  "tags": ["内容", "工具"],
  "i18n": {
    "zh-CN": { "keywords": ["样例", "演示"] },
    "en": { "title": "Example", "about": "What it does, in one sentence", "keywords": ["sample", "demo"] }
  },
  "source": {
    "name": "someone",
    "url": "https://someone.github.io/eavekit-source",
    "key": "ZXhhbXBsZSBrZXksIHJlcGxhY2Ugd2l0aCB5b3VycyE="
  }
}
```

| 字段 | 内容 |
|---|---|
| `format` | 固定写 `1` |
| `name` | 插件名，与插件类的 `name` 相同 |
| `title`、`about` | 名称和一句话用途，纯文字 |
| `authors` | 作者的 GitHub 用户名，可以有多个，不写 `@` |
| `repository` | 源码地址，必须是文件所在的仓库 |
| `tags` | 可选。功能标签，最多 8 个，只能从以下标签中选择，不认识的会被忽略：内容、网站、文件、工具、通知、安全、数据、运维。以 [tags.toml](../tags.toml) 为准 |
| `i18n` | 可选。其他语言的名称和说明，以及搜索关键词。键名是语言代码，例如 `zh-CN`、`en`；`title`、`about`、`keywords` 都可以不写，没有写的用外层的 `title` 和 `about`。关键词只用于搜索，不显示 |
| `source` | 可选。作者自己的来源：名称、地址和公钥。来源的做法见[插件管理的说明](https://github.com/eavekit/eavekit-plugin-manager#来源和链接) |

格式可以用 [eavekit-plugin.schema.json](eavekit-plugin.schema.json) 校验，不能有其他字段。

- 没有写 `source` 的只展示，不能安装。
- 内容由作者自己填写。收录后会标注“已审核”，没有收录的不加标签。
- 安装时，站长要在后台信任作者的公钥，并验证身份。官网不能代替站长安装。
- 公钥变更后，已经信任过的站长需要重新信任。请妥善保管私钥。
- 官网可以不展示或隐藏任何仓库，例如冒用他人名称、内容不实或含有恶意代码的仓库。

`authors` 中应包含仓库的所有者。仓库属于组织时，页面同时显示组织名，由访问者自行核对。
