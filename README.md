# 屋檐插件目录

[屋檐 EaveKit](https://github.com/eavekit/eavekit) 的公开插件，以及后台“插件管理”默认使用的官方更新源。

[![更新](https://img.shields.io/github/actions/workflow/status/eavekit/awesome-eavekit/update.yml?branch=main&label=%E6%9B%B4%E6%96%B0)](https://github.com/eavekit/awesome-eavekit/actions/workflows/update.yml)
![插件](https://img.shields.io/badge/%E6%8F%92%E4%BB%B6-19%20%E4%B8%AA-blue)
[![许可证](https://img.shields.io/github/license/eavekit/awesome-eavekit?label=%E8%AE%B8%E5%8F%AF%E8%AF%81)](LICENSE)

<!-- 本页由 tools/build.py 生成，说明文字改 tools/README.in.md，收录的仓库改 plugins.toml -->

## 框架

| | 名称 | 用途 | 作者和来源 | 最新版本 |
|---|---|---|---|---|
| | [屋檐框架](https://github.com/eavekit/eavekit) | 屋檐：让不同的网站后台共用同一批功能插件的薄框架 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit](https://github.com/eavekit/eavekit) | [0.1.31](https://github.com/eavekit/eavekit/releases/tag/v0.1.31) |

## 插件

| | 插件 | 用途 | 作者和来源 | 最新版本 | 要求的框架版本 |
|---|---|---|---|---|---|
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/safety-tile.svg" width="32" alt=""> | [安全防护](https://github.com/eavekit/eavekit-plugin-safety) | 提供加密、限流、封禁和防篡改的操作日志 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-safety](https://github.com/eavekit/eavekit-plugin-safety) | [0.1.11](https://github.com/eavekit/eavekit-plugin-safety/releases/tag/v0.1.11) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/login-tile.svg" width="32" alt=""> | [登录](https://github.com/eavekit/eavekit-plugin-login) | 无密码登录后台，支持通行密钥、动态验证码和多个用户 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-login](https://github.com/eavekit/eavekit-plugin-login) | [0.3.0](https://github.com/eavekit/eavekit-plugin-login/releases/tag/v0.3.0) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/backup-tile.svg" width="32" alt=""> | [备份](https://github.com/eavekit/eavekit-plugin-backup) | 每日加密备份，定期恢复演练，支持异地备份 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-backup](https://github.com/eavekit/eavekit-plugin-backup) | [0.2.12](https://github.com/eavekit/eavekit-plugin-backup/releases/tag/v0.2.12) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/manager-tile.svg" width="32" alt=""> | [插件管理](https://github.com/eavekit/eavekit-plugin-manager) | 安装、更新、停用和卸载插件，失败时自动回退 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-manager](https://github.com/eavekit/eavekit-plugin-manager) | [0.9.4](https://github.com/eavekit/eavekit-plugin-manager/releases/tag/v0.9.4) | `>=0.1.23 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/mail-tile.svg" width="32" alt=""> | [邮件](https://github.com/eavekit/eavekit-plugin-mail) | 为其他插件提供邮件发送，失败时自动重试 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-mail](https://github.com/eavekit/eavekit-plugin-mail) | [0.2.8](https://github.com/eavekit/eavekit-plugin-mail/releases/tag/v0.2.8) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/alerts-tile.svg" width="32" alt=""> | [告警](https://github.com/eavekit/eavekit-plugin-alerts) | 监测站点异常并发送告警，未恢复时每日提醒，恢复后通知 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-alerts](https://github.com/eavekit/eavekit-plugin-alerts) | [0.2.7](https://github.com/eavekit/eavekit-plugin-alerts/releases/tag/v0.2.7) | `>=0.1.23 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/comments-tile.svg" width="32" alt=""> | [评论](https://github.com/eavekit/eavekit-plugin-comments) | 网站评论，支持审核、回复、封禁和访客登录 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-comments](https://github.com/eavekit/eavekit-plugin-comments) | [0.3.6](https://github.com/eavekit/eavekit-plugin-comments/releases/tag/v0.3.6) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/publish-tile.svg" width="32" alt=""> | [发布](https://github.com/eavekit/eavekit-plugin-publish) | 将发布的内容提交到 GitHub，失败时自动重试 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-publish](https://github.com/eavekit/eavekit-plugin-publish) | [0.2.9](https://github.com/eavekit/eavekit-plugin-publish/releases/tag/v0.2.9) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/writing-tile.svg" width="32" alt=""> | [写作](https://github.com/eavekit/eavekit-plugin-writing) | 编辑文章和网站资料，自动保存草稿，确认后发布 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-writing](https://github.com/eavekit/eavekit-plugin-writing) | [0.2.19](https://github.com/eavekit/eavekit-plugin-writing/releases/tag/v0.2.19) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/deploy-tile.svg" width="32" alt=""> | [网站上线](https://github.com/eavekit/eavekit-plugin-deploy) | 在后台发布网站新版本，支持回退 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-deploy](https://github.com/eavekit/eavekit-plugin-deploy) | [0.1.7](https://github.com/eavekit/eavekit-plugin-deploy/releases/tag/v0.1.7) | `>=0.1.23 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/visits-tile.svg" width="32" alt=""> | [访问统计](https://github.com/eavekit/eavekit-plugin-visits) | 统计访客数、页面浏览量和访问来源，无需在网页中加入脚本 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-visits](https://github.com/eavekit/eavekit-plugin-visits) | [0.1.12](https://github.com/eavekit/eavekit-plugin-visits/releases/tag/v0.1.12) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/search-tile.svg" width="32" alt=""> | [检索](https://github.com/eavekit/eavekit-plugin-search) | 全站搜索，支持关键词、拼音和语义搜索，结果遵循访问权限 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-search](https://github.com/eavekit/eavekit-plugin-search) | [0.3.2](https://github.com/eavekit/eavekit-plugin-search/releases/tag/v0.3.2) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/drive-tile.svg" width="32" alt=""> | [网盘](https://github.com/eavekit/eavekit-plugin-drive) | 网盘：文件夹、上传秒传、历史版本、回收站、预览和检索 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-drive](https://github.com/eavekit/eavekit-plugin-drive) | [0.2.3](https://github.com/eavekit/eavekit-plugin-drive/releases/tag/v0.2.3) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/photos-tile.svg" width="32" alt=""> | [照片识别](https://github.com/eavekit/eavekit-plugin-photos) | 照片识别：认出文字、人脸和场景，按人、事件和地点归类 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-photos](https://github.com/eavekit/eavekit-plugin-photos) | [0.3.2](https://github.com/eavekit/eavekit-plugin-photos/releases/tag/v0.3.2) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/sponsor-tile.svg" width="32" alt=""> | [赞助名单](https://github.com/eavekit/eavekit-plugin-sponsor) | 同步爱发电赞助，确认后加入网站赞助名单 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-sponsor](https://github.com/eavekit/eavekit-plugin-sponsor) | [0.3.0](https://github.com/eavekit/eavekit-plugin-sponsor/releases/tag/v0.3.0) | `>=0.1.13 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/downloads-tile.svg" width="32" alt=""> | [软件下载](https://github.com/eavekit/eavekit-plugin-downloads) | 在自己的网站上分发软件安装包，支持自动获取新版本、手动上传和回退 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-downloads](https://github.com/eavekit/eavekit-plugin-downloads) | [0.4.1](https://github.com/eavekit/eavekit-plugin-downloads/releases/tag/v0.4.1) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/database-tile.svg" width="32" alt=""> | [数据库](https://github.com/eavekit/eavekit-plugin-database) | 查看数据库容量、各插件占用和连接数 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-database](https://github.com/eavekit/eavekit-plugin-database) | [0.1.1](https://github.com/eavekit/eavekit-plugin-database/releases/tag/v0.1.1) | `>=0.1.25 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/notes-tile.svg" width="32" alt=""> | [便签](https://github.com/eavekit/eavekit-plugin-notes) | 记录简短便签 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-notes](https://github.com/eavekit/eavekit-plugin-notes) | [0.2.7](https://github.com/eavekit/eavekit-plugin-notes/releases/tag/v0.2.7) | `>=0.1.13 <0.2` |
| <img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/transfer-tile.svg" width="32" alt=""> | [快传](https://github.com/eavekit/eavekit-plugin-transfer) | 在设备之间传输文件和文字，只需浏览器 | [muyangplus](https://github.com/muyangplus) · [eavekit/eavekit-plugin-transfer](https://github.com/eavekit/eavekit-plugin-transfer) | [0.2.1](https://github.com/eavekit/eavekit-plugin-transfer/releases/tag/v0.2.1) | `>=0.1.23 <0.2` |

“最新版本”是各插件最新的正式发布。装在一起测试过的版本组合见框架的[官方名单](https://github.com/eavekit/eavekit/blob/main/eavekit/official.toml)。

## 投稿

其他开发者的插件可以提交登记，要求和审核标准见[投稿说明](docs/submit.md)。目前只接受登记，不放进上面的列表和更新源。

## 相关项目

- [插件模板](https://github.com/eavekit/eavekit-plugin-template)：编写新插件的起点
- [窗闩 SunLatch](https://github.com/eavekit/sunlatch)：通行密钥、加密备份和网页防护
- [明瓦 SunTile](https://github.com/eavekit/suntile)：静态网站生成器

## 官方更新源

插件管理 0.9.3 起内置此来源，无需填写地址和公钥。插件发布新版本后自动收录，通常只需几分钟。后台每 6 小时读取一次，在“插件管理”中点击“检查更新”可立即读取。安装和更新仍需管理员在后台验证身份，不会自动安装。

- 地址：`https://eavekit.github.io/awesome-eavekit`
- 备用地址：本仓库的 `site` 分支，内容相同
- 当前清单：第 10 份，有效期至 2027-04-01，到期前自动重新签名
- 停用或更换为自己的来源，见[插件管理的说明](https://github.com/eavekit/eavekit-plugin-manager#来源和链接)

收录规则、签名方式，以及密钥泄露时的处理，见[签名和安全](docs/signing.md)。需要自建镜像时，见[镜像](docs/mirror.md)。

## 许可证

[Apache-2.0](LICENSE)。各插件使用各自仓库中的许可证。
