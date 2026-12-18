# 白嫖雷达 baipiao-radar

免费 AI 额度到期雷达：先用快过期的，别让白嫖清零。

LibTV 今天清零、可灵灵感值这周过期、火山方舟免费 Token 还有 5 个月——
额度领了一堆，真正亏钱的是忘了用。这个小工具把你领到的免费额度记在一处，
按紧急程度排序，告诉你今天先烧哪家的。

零依赖、纯本地、不登录任何账号、不碰你的 API Key。

## 快速开始

```bash
python3 baipiao_radar.py add kling 78 --days 0        # 可灵 78 灵感值，今天到期
python3 baipiao_radar.py add libtv 35 --days 0        # LibTV 35 积分，今天清零
python3 baipiao_radar.py add volcengine 500000 --days 160
python3 baipiao_radar.py list                         # 按紧急程度排序
python3 baipiao_radar.py soon --within 7              # 只看一周内到期的
python3 baipiao_radar.py use LibTV 15                  # 用掉 15，扣减
python3 baipiao_radar.py checkin                      # 每日签到额度记账（同日不重复）
python3 baipiao_radar.py export board.html            # 导出 HTML 看板
python3 baipiao_radar.py presets                      # 内置平台预设
```

数据默认存在 `~/.baipiao-radar.json`，可用 `--db` 或环境变量 `BAIPIAO_RADAR_DB` 改路径。

## 内置预设

LibTV、可灵、即梦、通义万相、WorkBuddy、豆包、火山方舟、腾讯 TokenHub。
预设只是记账起点，平台规则随时会变，额度与到期日以平台内显示为准。

## 为什么不自动抓额度？

自动登录抓取要交账号凭证、容易触发风控、平台一改版就全挂。
手动记一笔只要 5 秒，数据永远在你自己手里。

## 开发

```bash
python3 -m unittest discover -s tests -v
```

## 路线图

- [ ] 更多平台预设（欢迎 PR 补充，附平台规则出处）
- [ ] 到期前系统通知（Windows/macOS/Linux）
- [ ] 按「每天能用多少」估算会不会过期浪费
- [ ] 导入/导出 CSV

## 许可证

MIT
