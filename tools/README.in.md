# 屋檐插件目录

简体中文 | [English](README.en.md)

[屋檐 EaveKit](https://github.com/eavekit/eavekit) 的公开插件，以及后台“插件管理”默认使用的官方更新源。

也可以在[官网插件页](https://www.muyangplus.top/projects/eavekit/plugins/)搜索、按标签筛选和查看截图。

[![更新](https://img.shields.io/github/actions/workflow/status/eavekit/awesome-eavekit/update.yml?branch=main&label=%E6%9B%B4%E6%96%B0)](https://github.com/eavekit/awesome-eavekit/actions/workflows/update.yml)
![插件](https://img.shields.io/badge/%E6%8F%92%E4%BB%B6-{{MANY}}%20%E4%B8%AA-blue)
[![许可证](https://img.shields.io/github/license/eavekit/awesome-eavekit?label=%E8%AE%B8%E5%8F%AF%E8%AF%81)](LICENSE)

<!-- 本页由 tools/build.py 生成，说明文字改 tools/README.in.md，收录的仓库改 plugins.toml -->

## 框架

| | 名称 | 用途 | 作者和来源 | 界面语言 | 下载 | 最新版本 |
|---|---|---|---|---|---|---|
| {{FRAMEWORK}}

## 插件

| | 插件 | 用途 | 作者和来源 | 界面语言 | 下载 | 最新版本 | 要求的框架版本 |
|---|---|---|---|---|---|---|---|
{{PLUGINS}}
{{WAITING}}
安装命令和装完以后要做的事，见[安装说明](docs/install.md)。

“界面语言”从最新版本的安装包中自动得出，界面文字全部翻译的才列出。“最新版本”是各插件最新的正式发布。装在一起测试过的版本组合见框架的[官方名单](https://github.com/eavekit/eavekit/blob/main/eavekit/official.toml)。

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
- 当前清单：第 {{SERIAL}} 份，有效期至 {{UNTIL}}，到期前自动重新签名
- 停用或更换为自己的来源，见[插件管理的说明](https://github.com/eavekit/eavekit-plugin-manager#来源和链接)

收录规则、签名方式，以及密钥泄露时的处理，见[签名和安全](docs/signing.md)。需要自建镜像时，见[镜像](docs/mirror.md)。

## 许可证

[Apache-2.0](LICENSE)。各插件使用各自仓库中的许可证。
