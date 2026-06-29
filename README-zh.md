# Zotero Local Save

中文 | [English](README.md)

一个用于 Codex 的 Zotero 本地导入 skill：让 Codex 下载论文 PDF，并通过本地 Zotero Desktop 创建条目、挂载附件。

这个项目的目标是尽量保持本地化：Codex 只把 PDF 下载到临时缓存目录，然后把元数据和本地 PDF 路径发给 Zotero Desktop，由 Zotero 自己把 PDF 导入到它管理的 `storage` 中。不需要 Zotero Web API key，也不会直接写 `zotero.sqlite`。

## 目录

- [功能](#功能)
- [安装 Skill](#安装-skill)
- [安装 Zotero Bridge 插件](#安装-zotero-bridge-插件)
- [快速使用](#快速使用)
- [papers.cool 会议论文导入](#paperscool-会议论文导入)
- [注意事项](#注意事项)
- [致谢](#致谢)

## 功能

- 下载论文 PDF，并生成 Zotero 可用的元数据。
- 保存论文到本地 Zotero，并自动挂载 PDF 附件。
- 创建或复用多级 Zotero 分类，例如 `vad/aaai/2025`。
- 从 `papers.cool` 的会议页面按关键词筛选论文并批量导入。
- 如果本地 Zotero bridge 不可用，可以退回到 PDF + RIS 文件的手动导入方式。

## 安装 Skill

把整个目录复制到 Codex skills 目录：

```bash
mkdir -p ~/.codex/skills
cp -R zotero-local-save ~/.codex/skills/
```

然后重启 Codex，让它重新发现 skill。

## 安装 Zotero Bridge 插件

这个 skill 需要一个 Zotero 本地插件。插件负责在 Zotero 进程内创建条目，并让 Zotero 自己导入本地 PDF。

先打包 XPI：

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/package_bridge.py
```

然后在 Zotero 中安装这个文件：

```text
~/.codex/skills/zotero-local-save/assets/codex-zotero-bridge.xpi
```

Zotero 菜单路径：

```text
Tools -> Add-ons / Plugins -> Install Add-on From File
```

安装后重启 Zotero，并验证本地 bridge 是否可用：

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/zotero_ping.py --bridge
```

如果正常，会看到类似结果：

```json
{"ok": true, "service": "codex-zotero-bridge"}
```

## 快速使用

安装 skill 和 Zotero bridge 之后，直接用自然语言给 Codex 发指令即可。

示例：

```text
下载这篇论文并保存到 Zotero：
https://arxiv.org/abs/2401.00001
```


```text
在 Zotero 里创建 vad/iclr/2025iclr 分类。
```

Codex 会根据请求调用这个 skill 里的辅助脚本，例如 `download_paper.py`、`save_to_zotero.py`、`create_collection.py` 或 `papers_cool_import.py`。

## papers.cool 会议论文导入

`papers.cool` 提供类似下面的会议论文页面：

```text
https://papers.cool/venue/AAAI.2025
https://papers.cool/venue/ICLR.2025
```

脚本会读取指定 venue 页面，解析论文标题、作者、摘要、关键词和 PDF 链接，然后按关键词过滤，下载匹配论文并可选导入 Zotero。

示例：从 AAAI 2025 中筛选 `video anomaly` 相关论文，并导入到 `vad/2025aaai`：

用户可以这样对 Codex 说：

```text
搜索 AAAI 2025 里 video anomaly 相关的论文，并导入到 Zotero 的 vad/2025aaai 分类下。
```

Codex 可能会执行：

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/papers_cool_import.py AAAI.2025 \
  --query "video anomaly" \
  --collection "vad/2025aaai" \
  --import-zotero
```

多个关键词默认是 OR 关系：

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/papers_cool_import.py AAAI.2025 \
  --query "video anomaly" \
  --query "video anomaly detection" \
  --collection "vad/2025aaai"
```

如果希望所有关键词都必须命中，添加 `--all`。

不加 `--import-zotero` 时，脚本只会下载 PDF 并生成 `.metadata.json` 文件，不会写入 Zotero。

## 注意事项

- 不要直接写 `zotero.sqlite`。
- 不要直接复制文件到 Zotero `storage`。
- Codex 下载的 PDF 只是临时源文件，最终附件路径由 Zotero 决定。
- 需要登录态、机构权限或浏览器 cookie 的出版社 PDF，可能无法被脚本直接下载。
- `assets/codex-zotero-bridge.xpi` 是由 `assets/codex-zotero-bridge/` 打包生成的；修改插件代码后需要重新运行 `package_bridge.py`。

## 致谢

感谢 [papers.cool](https://papers.cool/) 提供按会议整理的论文索引，本项目的批量导入流程基于该索引完成论文筛选与下载。
