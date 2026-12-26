# Router Intelligence — 免费数据源 MVP

全球消费级路由器新品、SKU 与价格追踪的轻量化起步项目。

## 当前能力
- FastAPI + SQLite：产品目录、价格快照、历史查询 API。
- 简单网页仪表盘：新品/SKU 列表、价格趋势图、来源与采集时间。
- 每日定时任务：读取 `config/products.json` 中配置的公开商品页。
- 仅尝试读取无需登录且允许自动访问的公开页面；遵守 robots.txt、网站条款和访问限制。
- 解析失败、被拒绝或页面缺少价格时记录失败状态，不绕过验证码、不伪造数据。

## 重要限制
- 当前没有任何已验证的 Amazon 或品牌商城实时数据接入。必须先由运营者确认商品 URL、站点条款及自动访问许可。
- Amazon 各站点可能阻止自动化访问；不保证可用。请优先使用网站明确允许的公开页面或官方接口。
- 销量字段暂不采集。评论数、排名不等同销量。
- 本项目不包含 Keepa 或其他付费价格 API。
- 不要将本地示例数据称为真实市场数据。

## 启动
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
打开 http://127.0.0.1:8000

## 首批监控对象\n首批 UK 测试 SKU：TP-Link Archer BE225、ASUS RT-BE92U、NETGEAR Nighthawk RS300、GL.iNet Flint 3。来源与 robots 核验记录见 `docs/initial-watchlist-and-source-check.md`。Amazon 精确 ASIN/商品页尚未确认，故 Amazon listings 保持未启用。\n\n## 配置商品
编辑 `config/products.json`，每个条目包含：
- `brand`, `model`, `sku`, `region`, `currency`, `url`, `source_type`
- `source_type` 为 `amazon` 或 `brand_official`
- `price_selector` 可选：经人工核验的 CSS 选择器。若不配置，程序只尝试常见的 `meta` price 标签。
- `enabled`: true/false

请只添加允许自动访问的页面。Amazon 页面若拒绝访问，保持失败状态，不尝试规避。

## 多渠道模型\n一个产品/SKU 可关联多个独立 listing（Amazon、品牌官方商城），每个 listing 有独立币种、URL、启用状态和价格快照。手动录入接口：`POST /api/listings/{listing_id}/manual-price`。\n\n## API
- `GET /api/products`
- `POST /api/products`
- `GET /api/prices?product_id=1&limit=100`
- `POST /api/collect` 手动触发一次采集
- `GET /api/health`

## 下一步
1. 逐个确认目标市场与商品 URL。
2. 为各品牌官方商城验证稳定的公开价格字段。
3. 检查每个 Amazon 站点的使用条款与可访问性。
4. 再决定是否启用对应站点采集；不允许的来源改为人工录入或官方授权数据源。
