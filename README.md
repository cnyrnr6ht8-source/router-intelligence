# Router Intelligence

全球消费级路由器新品与价格监控平台（MVP 0.2）。

## 当前状态

项目源码包已在本次对话中生成，尚未成功上传到本仓库。仓库目前仅保留初始化 README；请勿将此状态视为源码部署完成。

## MVP 0.2 设计

- FastAPI + SQLite 后端与网页仪表盘
- 产品/SKU 与多渠道 listing 分离建模
- 价格快照记录地区、币种、渠道、来源 URL 和采集时间
- 每日采集框架；免费数据源优先，不使用 Keepa 等付费价格 API
- 遵守 robots.txt、服务条款和访问限制；无法核验时 fail closed

## 首批英国测试型号

TP-Link Archer BE225、ASUS RT-BE92U、NETGEAR Nighthawk RS300、GL.iNet Flint 3 / GL-BE9300。

## 限制

MVP 尚未完成端到端运行测试；Amazon listing 未启用，GL.iNet 自动采集保持关闭。公开页面展示价不代表程序已成功采集价格快照。
