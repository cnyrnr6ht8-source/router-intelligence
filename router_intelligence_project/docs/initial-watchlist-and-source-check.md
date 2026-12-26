# 首批监控 SKU 与来源核验（2026-12-26）

## 说明
本清单是第一批测试对象，所有当前价格都是本轮公开网页检索到的品牌官方页面展示值，不代表本地采集程序已成功保存价格快照。Amazon 精确 ASIN/商品页尚未确认，因此没有把搜索结果页当作商品页，也没有开启 Amazon 自动采集。

## SKU
| 品牌 | 型号 | 地区 | 官方页面公开价 | 采集决定 |
|---|---|---|---:|---|
| TP-Link | Archer BE225 | UK | 未见明确价格 | 官方产品页可作新品/规格源；价格需另行确认 |
| ASUS | RT-BE92U | UK | £229.99（ASUS UK eShop 页面检索展示） | 官方页面可用；需检查实际价格字段 |
| NETGEAR | Nighthawk RS300 | UK | £249.99（页面同时展示原价 £299.99） | 官方页面展示价格；待程序字段测试 |
| GL.iNet | Flint 3 / GL-BE9300 | UK | £178.99 | 页面价格可见，但本轮无法核验 robots.txt，自动采集关闭 |

## 官方来源
- TP-Link Archer BE225: https://www.tp-link.com/uk/home-networking/wifi-router/archer-be225/
- ASUS RT-BE92U: https://www.asus.com/uk/networking-iot-servers/wifi-routers/asus-wifi-routers/asus-rt-be92u/
- ASUS UK eShop price listing: https://www.asus.com/uk/store/networking-iot-servers/wifi-routers/?Spec=210142
- NETGEAR RS300: https://www.netgear.com/uk/home/wifi/routers/rs300/
- GL.iNet Flint 3: https://www.gl-inet.com/en-gb/products/gl-be9300/

## Robots.txt 本轮核验
- TP-Link: https://www.tp-link.com/robots.txt — `User-agent: *` 未禁止上述产品路径；仍须运行时检查。
- ASUS: https://www.asus.com/robots.txt — `User-agent: *` 仅列出部分搜索/筛选参数路径；产品页路径未列为禁止。
- NETGEAR: https://www.netgear.com/robots.txt — `User-agent: *` 仅列出若干 PDF/错误页路径；RS300 产品页路径未列为禁止。
- GL.iNet: robots.txt 本轮无法读取，按 fail-closed 规则禁用自动采集。
- Amazon UK: robots.txt 本轮无法通过当前检索环境核验；且精确 ASIN 尚未确认，Amazon listing 全部保持未配置/关闭。

## 重要
Robots.txt 不是完整的服务条款授权。实际部署前仍需遵守各网站 Terms of Service、速率限制和适用法律。不得绕过验证码、登录、访问控制或 403/429。
