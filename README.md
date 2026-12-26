# Router Intelligence｜GitHub 原生部署版

全球消费级路由器新品、SKU 与公开价格监控。第一版使用 **GitHub Pages + GitHub Actions + JSON**，不需要常驻服务器、FastAPI 服务或付费价格 API。

## 架构
- site/：静态仪表盘，由 GitHub Pages 托管。
- scripts/collect.py：每日运行的 Python 采集脚本。
- .github/workflows/daily-collect.yml：每天 04:00 UTC 执行，也支持手动运行。
- config/products.json：产品、地区 SKU 和数据源配置。
- data/market_data.json：最新采集结果，供网页读取。
- data/price_history.json：成功核验的历史价格观察。

## 部署与运行
1. 在 GitHub 仓库打开 Settings → Pages。
2. 在 Build and deployment → Source 中选择 GitHub Actions。
3. 确认 Settings → Actions → General → Workflow permissions 允许 workflow 写入仓库内容（contents: write）。
4. 打开 Actions → Daily router market collection → Run workflow，手动运行首次采集。
5. 工作流成功后，Pages 会自动部署；公开网址通常为 https://<owner>.github.io/<repository>/。

## 数据源与合规
- 仅采集配置为启用的 HTTPS 公开产品页。
- 运行时检查 robots.txt；无法读取时 fail closed。
- 不绕过登录、验证码、403/429、速率限制或其他访问控制。
- robots.txt 不是服务条款授权；启用来源前仍需确认网站条款。
- 不使用 Keepa 或其他付费价格 API。
- Amazon 精确商品 URL/ASIN 未核验前保持关闭；GL.iNet 因 robots.txt 无法核验而保持关闭。
- 页面未提供可靠结构化价格字段时，不猜测价格。
- 初始数据不包含虚构价格；首次采集成功后才会生成历史价格点。

## 首批英国测试 SKU
TP-Link Archer BE225、ASUS RT-BE92U、NETGEAR Nighthawk RS300、GL.iNet Flint 3（GL-BE9300）。请在 config/products.json 中维护区域 SKU 与 listing。

## 时间
每日计划时间为 04:00 UTC。夏令时期间相当于英国当地 05:00，冬令时期间相当于英国当地 04:00。GitHub scheduled workflow 可能延迟启动，不保证精确分钟执行。

## 重要限制
GitHub Pages 只托管静态网页，不能运行 FastAPI；GitHub Actions 是定时任务执行环境，不是持续在线服务器。若未来需要用户登录、实时查询或安全保存第三方 API 密钥，再考虑独立后端服务。
