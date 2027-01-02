# Submit a plugin

[简体中文](../submit.md) | English

For EaveKit plugins written by other developers. If this page differs from the Chinese version, the Chinese version applies.

**For now we only register plugins.** Registered plugins don't go into the official source and don't appear in “Market” in the admin panel. This page will be updated when that changes.

Once a plugin is listed, it's marked “Reviewed”. That means it was checked against this page when it was listed, not that it's free of problems. Plugins that are only registered don't get the mark. Decide for yourself whether you trust the author before you install.

## How to submit

1. Publish a stable release in your own public repository, with the packages and `SHA256SUMS`. You can start from the [plugin template](https://github.com/eavekit/eavekit-plugin-template).
2. Fork this repository and add an entry at the end of [submitted.toml](../../submitted.toml). The example at the top of the file shows the format. Submit one plugin at a time.
3. Open a pull request that says what the plugin does and which framework versions you tested.

The GitHub account that opens the pull request must be one of the listed authors or the owner of the source repository. If an organization owns the repository, the submitter must be a public member of it, or the repository must say that they maintain it.

## What to provide

| Field | What it holds |
|---|---|
| `repo`, `id` | The public source repository and its GitHub ID. To find the ID, run `gh api repos/OWNER/REPO --jq .id` |
| `authors` | The authors' GitHub usernames, one or more |
| `title`, `about` | The name, and what it does in one sentence |
| `license` | The SPDX name of the license. The repository must contain the full text |
| `permissions` | Every permission the plugin declares and what it's used for |
| `data` | What data it stores and where. Describe personal information separately |
| `network` | The external addresses it connects to and why. Write `[]` if there are none |
| `version`, `commit` | A fixed version and its full commit hash. Branch names aren't accepted |
| `wheel`, `web` | The SHA-256 of the packages. Leave out `web` if there's no frontend |

The plugin's name can't be the same as an existing plugin's. Its name and icon mustn't make people think it's the work of another project.

## What we check

- The packages match the source at the given commit, and can be rebuilt to confirm it.
- The source is readable. No obfuscated code, and no code downloaded and run later.
- Permissions, stored data and external connections match the description, with no unnecessary permissions.
- Login and permissions are checked correctly, and passwords, keys and other sensitive content aren't logged.
- It's clear where dependencies come from, and they have no known serious vulnerabilities.
- It can be installed, disabled, uninstalled and upgraded without affecting other plugins.
- The license allows redistribution.

The maintainers review by hand. There's no fixed timeline, and a plugin may be turned down.

## New versions

Open a new pull request for each new version, with the updated version, commit hash and SHA-256. It's reviewed again. New versions aren't added automatically.

## Removal

A registration is removed if:

- Malicious code is found, or a serious vulnerability isn't fixed in time.
- The files or tag of a registered version are replaced.
- The plugin doesn't do what it says, or hides permissions, data or external connections.
- The repository is deleted, made private, transferred or changes authors without a new submission.
- It infringes someone's rights, or the author asks for it to be removed.

If you find a problem, open an issue in this repository. For a vulnerability that isn't public yet, leave out the details and just say that you need to get in touch privately.

## Appear on the website without submitting

The [plugin page of the website](https://www.muyangplus.top/projects/eavekit/plugins/) is live and shows only listed plugins for now. Later it will also show public repositories with the `eavekit-plugin` topic, with no pull request needed. You can prepare now:

1. Add the topic `eavekit-plugin` under “About” in your GitHub repository.
2. Put an `eavekit-plugin.json` in the root of the default branch:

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

| Field | What it holds |
|---|---|
| `format` | Always `1` |
| `name` | The plugin's name, the same as `name` in the plugin class |
| `title`, `about` | The name, and what it does in one sentence. Plain text |
| `authors` | The authors' GitHub usernames, one or more, without `@` |
| `repository` | The address of the source. It must be the repository the file is in |
| `tags` | Optional. Up to 8 tags, written in Chinese and chosen from this list. Others are ignored: `内容` (Content), `网站` (Website), `文件` (Files), `工具` (Tools), `通知` (Notifications), `安全` (Security), `数据` (Data), `运维` (Operations). [tags.toml](../../tags.toml) has the current list |
| `i18n` | Optional. The name and description in other languages, and search keywords. Each key is a language code such as `zh-CN` or `en`. `title`, `about` and `keywords` can each be left out, and the outer `title` and `about` are used instead. Keywords are only for search and aren't shown |
| `source` | Optional. The author's own source: name, address and public key. To set one up, see the [Plugin Manager README](https://github.com/eavekit/eavekit-plugin-manager/blob/main/README.en.md#sources-and-links) |

You can check the file against [eavekit-plugin.schema.json](../eavekit-plugin.schema.json). Other fields aren't allowed.

- Without a `source`, the plugin is shown but can't be installed.
- Authors fill in this information themselves. Once a plugin is listed it's marked “Reviewed”. Unlisted ones have no mark.
- To install one, the site owner has to trust the author's public key in the admin panel and verify their identity. The website can't install anything for them.
- If the public key changes, site owners who already trust it have to trust it again. Keep the private key safe.
- The website may leave out or hide any repository, for example one that impersonates someone, makes false claims or contains malicious code.

`authors` should include the owner of the repository. If an organization owns it, the page also shows the organization's name so that visitors can check for themselves.
