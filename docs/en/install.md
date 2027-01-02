# Install a plugin

[简体中文](../install.md) | English

There are two ways. If your site has Plugin Manager, install from the admin panel, no command line needed. If it doesn't, use the commands below to install the plugin on your site, then add it to the configuration.

## Install from the admin panel

Open “Market” in Plugin Manager, choose a plugin, confirm and verify your identity. The plugins it depends on are installed with it. If the installation fails, everything is rolled back automatically.

## Install with commands

The commands for each plugin are in the `install` field of its row in the [list](https://eavekit.github.io/awesome-eavekit/index.json). Only the latest version has them, and they're updated after each release. The commands use full GitHub Releases addresses and check the SHA-256. If it doesn't match, nothing is installed.

**Always use the full addresses.** These packages are published only on the Releases page of each repository. If you use just the short name, you'll get a different package with the same name. The commands already include the framework, shared packages and required plugins, so don't remove any of them.

### Backend

You need Python 3.12 or later. For example, to install Notes:

```bash
pip install \
  "eavekit @ https://github.com/eavekit/eavekit/releases/download/vVERSION/eavekit-VERSION%2Beave-py3-none-any.whl#sha256=CHECKSUM" \
  "eavekit-notes @ https://github.com/eavekit/eavekit-plugin-notes/releases/download/vVERSION/eavekit_notes-VERSION%2Beave-py3-none-any.whl#sha256=CHECKSUM"
```

The `+` in file names is written as `%2B` in addresses.

### Frontend

You need Node.js, `curl` and `sha256sum`. On Windows, run the commands in Git Bash. On macOS, replace `sha256sum -c` with `shasum -a 256 -c`.

```bash
curl -fL --remote-name-all \
  https://github.com/eavekit/eavekit/releases/download/vVERSION/eavekit-web-VERSION.tgz \
  https://github.com/eavekit/eavekit-plugin-notes/releases/download/vVERSION/eavekit-notes-web-VERSION.tgz &&
printf '%s\n' 'CHECKSUM  eavekit-web-VERSION.tgz' 'CHECKSUM  eavekit-notes-web-VERSION.tgz' | sha256sum -c &&
npm install ./eavekit-web-VERSION.tgz ./eavekit-notes-web-VERSION.tgz
```

npm can't check a checksum on the command line, so the files are downloaded and checked first. Keep them, because `package.json` refers to them. We recommend committing them with your site.

### After installing

1. Add the plugin to your site's configuration. See [Connect a site](https://github.com/eavekit/eavekit/blob/main/docs/en/connect-a-site.md#3-list-the-plugins). The plugin's README lists the parameters and settings it needs.
2. Back up the database, then run `kit.prepare()` to upgrade it. See [Create the tables](https://github.com/eavekit/eavekit/blob/main/docs/en/connect-a-site.md#4-create-the-tables).
3. Rebuild the site's frontend and restart the service.

## Fields in the list

| Field | What it holds |
|---|---|
| `plugins[].file`, `plugins[].sha256` | The `.eave` package used by the admin panel and its SHA-256. Its address is the folder of the list plus the file name |
| `plugins[].packages.wheel`, `.web` | The `file` name, download `url` and `sha256` of the backend and frontend packages |
| `plugins[].install.pip`, `.npm` | The full commands that install the latest version. Missing when a plugin it depends on isn't listed |
| `plugins[].i18n` | The name, description and search keywords in other languages, for example `i18n.en.title` |
| `plugins[].tags`, `tag_names` | The plugin's tags, in Chinese, and the table with their names in other languages |
| `plugins[].languages` | The languages this version's interface supports, for example `["zh-CN", "en"]`. The first one is always `zh-CN`. Use the latest version's row to filter by language |
| `libraries` | Shared packages used by plugins. You don't need to install them separately |

An [automatic check](../../.github/workflows/install.yml) runs every command in a fresh environment, once for each change and once a day.
