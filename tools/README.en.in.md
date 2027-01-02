# EaveKit Plugin Directory

[简体中文](README.md) | English

Public plugins for [EaveKit](https://github.com/eavekit/eavekit), and the official source that Plugin Manager uses by default.

You can also search, filter by tag and see screenshots on the [plugin page of the website](https://www.muyangplus.top/projects/eavekit/plugins/).

[![Update](https://img.shields.io/github/actions/workflow/status/eavekit/awesome-eavekit/update.yml?branch=main&label=update)](https://github.com/eavekit/awesome-eavekit/actions/workflows/update.yml)
![Plugins](https://img.shields.io/badge/plugins-{{MANY}}-blue)
[![License](https://img.shields.io/github/license/eavekit/awesome-eavekit?label=license)](LICENSE)

<!-- 本页由 tools/build.py 生成，说明文字改 tools/README.en.in.md，名称和说明改 words.toml -->

## Framework

| | Name | What it does | Author and code | Languages | Download | Latest version |
|---|---|---|---|---|---|---|
| {{FRAMEWORK}}

## Plugins

| | Plugin | What it does | Author and code | Languages | Download | Latest version | Framework version required |
|---|---|---|---|---|---|---|---|
{{PLUGINS}}
{{WAITING}}
For the install commands and what to do afterwards, see [Install a plugin](docs/en/install.md).

“Languages” is worked out from the packages of the latest version. A language is listed only when the whole interface has been translated. “Latest version” is each plugin's latest stable release. For a set of versions tested together, see the framework's [official list](https://github.com/eavekit/eavekit/blob/main/eavekit/official.toml).

Pages marked “Chinese” haven't been translated yet.

## Submit a plugin

Other developers can register their plugins. See [Submit a plugin](docs/en/submit.md) for what we need and how we review. For now we only register them. They don't appear in the list above or in the official source.

## Related projects

- [Plugin template](https://github.com/eavekit/eavekit-plugin-template): a starting point for new plugins
- [SunLatch](https://github.com/eavekit/sunlatch): passkeys, encrypted backups and web protection
- [SunTile](https://github.com/eavekit/suntile): a static site generator

## Official source

Plugin Manager 0.9.3 and later come with this source, so there's no address or public key to fill in. New plugin versions are usually added within a few minutes of release. The admin panel reads the source every 6 hours, or right away when you select “Check for updates” in Plugin Manager. Nothing is installed automatically: an administrator has to verify their identity for every install and update.

- Address: `https://eavekit.github.io/awesome-eavekit`
- Backup address: the `site` branch of this repository, with the same content
- Current list: no. {{SERIAL}}, valid until {{UNTIL}} and signed again before it expires
- To turn it off or use your own source, see the [Plugin Manager README](https://github.com/eavekit/eavekit-plugin-manager/blob/main/README.en.md#sources-and-links)

For what gets listed, how the list is signed and what happens if a key leaks, see [Signing and security](docs/signing.md) (Chinese). To run your own mirror, see [Mirrors](docs/mirror.md) (Chinese).

## License

[Apache-2.0](LICENSE). Each plugin is covered by the license in its own repository.
