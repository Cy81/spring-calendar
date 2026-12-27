# 2027 春招时间线

这是一个个人开源项目，整理 2027 届春招、校招和暑期实习的时间线与内推码，提供可筛选的离线静态网页和可订阅的 `.ics` 日历。页面信息来自公开渠道，仅用于求职信息汇总。

在线地址：<https://cy81.github.io/spring-calendar/>　源码仓库：<https://github.com/Cy81/spring-calendar>

[![CI](https://github.com/Cy81/spring-calendar/actions/workflows/ci.yml/badge.svg)](https://github.com/Cy81/spring-calendar/actions/workflows/ci.yml)

## 功能

- 按招聘季、批次、状态、岗位方向、关键词和内推码筛选
- 筛选条件同步写入 URL，支持复制分享和刷新后恢复
- 根据本地日期显示进行中、即将开始和已结束状态
- 一键复制内推码，下载全部日历或单条「加入日历」的公司日历
- 「我的投递」本地记录，支持只看已投公司
- PWA 离线访问与安装
- 跟随系统的深色模式
- 提供 iPhone、Android、Outlook 和电脑端日历订阅说明
- Python 标准库加 PyYAML 生成 JSON、离线数据脚本和 RFC 5545 日历
- GitHub Actions CI 自动校验、构建和测试，并部署到 GitHub Pages

## 目录结构

```text
data/companies.yaml          种子数据
scripts/validate.py          数据校验
scripts/build.py             静态文件和日历构建
public/index.html            页面入口
public/app.js                页面交互
public/styles.css            页面样式
public/manifest.webmanifest  PWA 配置
public/sw.js                 Service Worker 离线缓存
public/icon.svg              PWA 日历图标
public/ics/                  单家公司日历
tests/test_build.py          构建与校验测试
.github/workflows/ci.yml     Pull Request / push 持续集成
.github/workflows/pages.yml  Pages 工作流
```

## 本地预览

```bash
python3 scripts/validate.py
python3 scripts/build.py
python3 -m http.server 8000 -d public
```

然后打开 <http://localhost:8000>。直接双击 `public/index.html` 也可以查看，页面会使用内置的 `data.js` 数据。

## 数据维护：新增一家公司

编辑 `data/companies.yaml`，保持字段枚举和日期格式正确，不要把未核实的信息写入数据。然后运行本地校验、构建和测试三连命令，确认通过后提交 Pull Request。

```bash
python3 scripts/validate.py
python3 scripts/build.py
python3 -m unittest discover -s tests -v
```

## URL 筛选参数

筛选条件会使用 `history.replaceState` 写入当前网址，不会增加浏览器历史记录。支持的参数如下：

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `q` | 搜索公司、岗位、城市或内推码 | `q=算法` |
| `season` | 招聘季 | `season=秋招` |
| `batch` | 批次 | `batch=提前批` |
| `status` | 状态 | `status=ongoing` |
| `ref` | 只看有内推码 | `ref=1` |
| `pos` | 岗位方向 | `pos=算法` |
| `applied` | 只看已投 | `applied=1` |

空筛选条件会自动从 URL 中移除。岗位方向选项来自当前数据中的岗位去重列表。

## 部署与日历订阅

将仓库推送到 GitHub 的 `main` 分支，并在仓库设置中启用 GitHub Pages 的 GitHub Actions 来源。工作流完成后，站点地址通常是 `https://<用户名>.github.io/<仓库名>/`，全部日历的订阅地址为该地址下的 `calendar.ics`。支持 webcal 的日历应用可以把 `https://` 替换为 `webcal://`。单家公司日历位于 `ics/<id>.ics`。

页面的「📅 如何订阅日历？」折叠说明覆盖 iPhone / iPad、Android、Outlook 和电脑端。每条日历记录都会提前 1 天提醒，部署后复制订阅链接即可让日历应用自动同步更新。

## CI

Pull Request 和 push 会运行 `.github/workflows/ci.yml`，依次执行数据校验、静态文件构建和单元测试。推送到 `main` 时，Pages 工作流会在部署前执行同样的校验和测试。

## 免责声明

本页信息来自公开渠道整理，仅供参考，请以各公司官方招聘公告为准。内推码和招聘状态可能随时变化，投递前请再次核对官方页面。

## Roadmap

- 持续更新春招数据
- 微信小程序
- 自动抓取与提醒
