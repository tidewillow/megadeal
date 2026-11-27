"""Dashboard copy and notification templates, independent of stored API values.

``ui`` accepts trusted source templates only, before interpolation/escaping of
records. It never processes assembled pages, fetched text or JSON payloads.
"""

from contextvars import ContextVar
from functools import lru_cache
import json
import re

LANG = ContextVar("megadeal_language", default="zh")
PAGE_URL = ContextVar("megadeal_page_url", default="/")
DEMO = ContextVar("megadeal_demo", default=False)

_COPY = {
    "Overview": "总览", "Deals": "福利", "Sources": "来源", "Catalog": "资源目录",
    "Trials": "试用", "Dispositions": "处理记录", "Reports": "报告", "Digest preview": "摘要预览",
    "Price protection": "价格保护", "Poll now": "立即拉取", "Verticals": "专题",
    "Settings": "设置", "Status": "状态", "Ledger": "账本", "Saved": "离线收藏",
    "Community": "社区", "Coupons": "优惠码", "Alerts": "提醒", "Deck": "分栏阅读",
    "Public deals and freebies. Local rules, local storage. Times are UTC.": "公开福利与免费资源，本地规则、本地存储。时间均为 UTC。",
    "Total deals": "福利总数", "New today": "今日新增", "Active": "有效",
    "Sources OK": "正常来源", "Sources failing": "异常来源", "Last poll:": "上次拉取：",
    "Never": "尚未执行", "Today's best": "今日精选", "Recent deals": "最新福利",
    "Browser extension": "浏览器扩展", "Issue browser extension token": "生成浏览器扩展令牌",
    "Issue an install token, shown once; paste it into the browser helper options. Revoke it here to stop API access immediately. Only salted hashes are stored.": "生成安装令牌后，请立即复制到扩展设置中，令牌仅显示一次。在此撤销即可立即停止 API 访问；服务端只保存加盐哈希。",
    "Token to revoke": "要撤销的令牌", "Revoke token": "撤销令牌",
    "Token issuance refused": "令牌生成被拒绝", "Token revoked": "令牌已撤销", "Token not revoked": "未能撤销令牌",
    "Search": "搜索", "Category": "分类", "Source": "来源", "Verdict": "判定",
    "Requirement": "领取要求", "All categories": "全部分类", "All sources": "全部来源",
    "All statuses": "全部状态", "All verdicts": "全部判定", "All requirements": "全部要求",
    "Email only": "仅需邮箱", "Other / unknown": "其他／未知", "Min score": "最低评分",
    "Sort": "排序", "Date": "日期", "Score": "评分", "Free only": "仅免费", "Filter": "筛选",
    "Clear": "清除", "Email-only push preference:": "仅推送邮箱即可领取的福利：",
    "ON": "已开启", "OFF": "已关闭", "Turn off": "关闭", "Turn on": "开启",
    "Previous": "上一页", "Next": "下一页", "of": "／", "matching deals": "条符合条件的福利",
    "Deal": "福利", "Method": "领取方式", "Published": "发布时间", "Actions": "操作",
    "Details": "详情", "Claim": "领取", "Claimed": "已领取", "Favorite": "收藏", "Favorited": "已收藏",
    "No deals yet. Poll now or change your filters.": "暂无福利，先拉取一次或调整筛选条件。",
    "Open original post": "查看原帖", "Summary": "简介", "Raw snippet": "原始片段", "All fields": "全部字段",
    "Name": "名称", "Kind": "类型", "URL": "链接", "Enabled": "已启用", "Disabled": "已停用",
    "Stale": "已陈旧",
    "Disable": "停用", "Enable": "启用", "Last OK": "上次成功", "Last error": "上次错误",
    "Last run": "上次运行", "None": "无", "Never polled": "尚未拉取", "running": "运行中",
    "fetched": "已抓取", "matched": "已匹配", "errors;": "次错误；", "Consecutive failures:": "连续失败次数：",
    "No sources configured.": "尚未配置来源。", "Unknown": "未知", "No records.": "暂无记录。",
    "Fraud score:": "折扣风险分：", "Disclosure:": "商家披露：", "Score breakdown": "评分明细",
    "Final score:": "最终评分：", "Rules: clamp(40 + method + category + recency + title signal − long-title penalty, 0, 100).": "规则：将 40＋领取方式＋分类＋时效＋标题信号－长标题扣分限制在 0～100 分。",
    "not recorded for this legacy row": "此历史记录未保留评分来源", "Component": "评分项", "Points": "分值",
    "Input / detail": "输入／说明", "Raw and cleaned URL": "原始链接与净化链接", "Raw URL": "原始链接",
    "Cleaned URL": "净化链接", "Open cleaned URL": "打开净化链接", "Price extraction and rules": "价格提取与规则",
    "Field": "字段", "Value": "值", "Matched rules:": "命中规则：", "Evidence verification": "证据核验",
    "Last check:": "上次核验：", "Never checked": "尚未核验", "Outcome:": "结果：",
    "No verified evidence supplied": "尚无已核验的证据", "Re-check page (network request)": "重新核验页面（会发起网络请求）",
    "Claim first, then check usability. A page check alone does not prove redemption.": "先领取，再检查是否可用。仅检查页面不能证明已成功兑换。",
    "Funnel stage": "核验环节", "Passed": "是否通过", "Triple alignment: parsed ⇄ mirror ⇄ raw": "三方对照：解析值 ⇄ 页面镜像 ⇄ 原始值",
    "Parsed": "解析值", "Page mirror": "页面镜像", "RAW": "原始值", "State": "状态",
    "Price observations": "价格观测", "Freshness:": "数据时效：", "Amount": "金额", "Currency": "币种",
    "Observed at": "观测时间", "No price history yet — not supplied, not estimated.": "暂无价格历史：没有提供的数据不会凭空估算。",
    "Daily observed price open high low close": "每日观测价格的开盘、最高、最低及收盘值",
    "Claim into My trials": "领取并记入我的试用", "Personal record only; no registration or mail is sent.": "仅记录个人信息，不会替你注册或发送邮件。",
    "Inbox expiry": "邮箱有效期", "Inbox visibility": "邮箱可见范围", "Not recorded": "未记录",
    "Public (shared temp-mail inbox)": "公开（共享临时邮箱）", "Private": "私有",
    "Free temp-mail inboxes are public/shared — never route a real account’s verification mail through one.": "免费临时邮箱通常公开共享，请勿用来接收真实账号的验证邮件。",
    "Auto-destroy inbox": "自动销毁临时邮箱", "Record claim": "记录领取",
    "Card required": "是否需要银行卡", "Quota kind": "额度类型", "All": "全部", "Yes": "是", "No": "否",
    "Free limit": "免费额度", "Quota": "额度规则", "License": "许可证", "License URL": "许可证链接",
    "Evidence": "依据", "Read date": "查阅日期", "Route before search": "搜索前先选渠道", "Media type": "资源类型",
    "Try in order": "按顺序尝试", "Excluded discovery candidates": "已排除的待查候选",
    "Seven entries above were verified 2026-11-26 against the provider’s own license page, with the quote recorded per entry. Unknown licenses and missing quotes stay excluded, never assumed free. Proprietary service plans need a separate license policy before publication.": "以上七条记录于 2026-11-26 对照提供方许可证页面核验，并逐条保留引文。许可证未知或缺少引文的条目仍被排除，不能推定免费。专有服务套餐须另行审核许可政策后才能发布。",
    "Candidate": "候选资源", "Why excluded": "排除原因", "My trials": "我的试用",
    "Claim → record → check usability. Dates are UTC; Keep/Cancel records your decision and does not cancel at the vendor. Free temp-mail inboxes are public/shared — never route a real account’s verification mail through one.": "领取 → 记录 → 检查可用性。日期均为 UTC；保留／取消仅记录你的决定，不会向商家执行取消操作。免费临时邮箱通常公开共享，请勿接收真实账号的验证邮件。",
    "Trial": "试用项目", "Deadline / renewal": "截止／续费日期", "Price after": "到期后价格", "Claim tools": "领取工具",
    "Notes": "备注", "Status / action": "状态／操作", "inbox: public (shared)": "邮箱：公开共享",
    "inbox: private": "邮箱：私有", "Vendor cancellation instructions": "商家取消说明", "Keep": "保留", "Cancel": "取消",
    "Why wasn’t this pushed?": "为什么没有推送？", "Fate": "处理结果", "Since": "起始日期", "Stats": "统计",
    "Time": "时间", "Title": "标题", "Reason": "原因", "Market report": "市场报告", "Build": "生成",
    "Full collected archive:": "已收录的全部归档：", "posts. Range:": "条。时间范围：", "Optional AI overview": "可选 AI 概览",
    "Category heat": "分类热度", "Count": "数量", "Daily trend": "每日趋势", "VPS price percentiles": "VPS 价格分位数",
    "Sources:": "数据来源：", "currencies are never mixed.": "不同币种分别统计。",
    "Preview only. Up to five items; links and selection come from stored deals.": "仅供预览，最多五条。内容和链接均来自已保存的福利。",
    "Rejected candidates": "未入选条目", "Really send digest to configured targets": "确认向已配置渠道发送摘要",
    "Really send a test notification": "确认发送测试通知", "Community Top 10": "社区精选前十",
    "PR submissions need review. No paid ranking inputs.": "PR 投稿须经审核，排名不接受付费干预。",
    "Vendor-published coupons": "商家发布的优惠码", "No affiliate relationship. Sample codes and unverified vendor publication are excluded.": "无推广分成关系。示例优惠码及未经核实的商家发布记录不予展示。",
    "Local ledger": "本地账本", "No bank connection, no email scanning — subscriptions are added by hand; data stays in the local database.": "不连接银行，不扫描邮件。订阅由你手动添加，数据保存在本地数据库中。",
    "Dates are never inferred. A draft needs explicit confirmation.": "日期不靠推断，草稿须由你明确确认。", "Cancel by:": "最晚取消日期：",
    "not provided": "未提供", "Cancel-by": "最晚取消日期", "Renewal": "续费日期", "Needs Attention": "需要关注",
    "Visitor reports": "用户反馈", "Savings": "节省金额", "Trial status": "试用状态",
    "Prices hidden unless explicitly requested. No bank connection, no email scanning.": "默认隐藏价格，须明确选择才显示。不连接银行，不扫描邮件。",
    "Offline saved copies": "已保存的离线副本", "offline copy": "离线副本", "True freebies": "真正免费",
    "Vendor page, reviewed terms, free price, vendor-published codes only. Expiry shown as recorded.": "仅展示有商家页面、已审核条款、免费价格及商家发布优惠码的记录；有效期按原记录显示。",
    "Not sent": "未发送", "First checks are intentionally silent. Failures remain visible.": "首次检查默认不推送，失败记录仍会保留展示。",
    "Deck reader": "分栏阅读", "Source reputation:": "来源信誉：", "unmeasured": "未测量",
    "Never paste tokens or passwords. Secret values are refused. Text-editor config editing is the fallback.": "请勿粘贴令牌或密码，含敏感值的设置会被拒绝。也可使用文本编辑器修改配置。",
    "Nonsecret settings JSON": "非敏感设置 JSON", "Save settings": "保存设置",
    "Saved; test changed channels/models with doctor.": "已保存；请用 doctor 检查更改后的渠道或模型。",
    "Refused: invalid settings or secret-like value.": "已拒绝：设置无效或含疑似敏感值。", "Save failed": "保存失败",
    "Collection status": "采集状态", "Observed checks only; unknown days are unmeasured, not 100% uptime": "仅反映已观测到的检查；未知日期表示未测量，不代表全天正常。",
    "Incidents": "异常记录", "Heartbeat:": "心跳：", "Review draft": "查看草稿", "Check prices first": "请先检查价格",
    "Outcome recorded": "结果已记录", "Recorded prices only, with no currency conversion. Unknown means no comparable observation. The deadline is your purchase date plus the recorded window; confirm the merchant’s rules yourself. Past deadlines stay visible; eligibility and outcomes need your manual review.": "仅使用已记录的价格，不做汇率换算。未知表示没有可比较的价格观测。截止日期由购买日期加上记录的申请期限计算，请自行核对商家规则。已过截止日期的记录仍会显示；资格与结果均需你手动审核。",
    "Deal ID": "福利 ID", "Purchase price": "购买价格", "Purchased at (UTC if no offset)": "购买时间（未注明时区时按 UTC）",
    "Claim window (days)": "申请期限（天）", "Record purchase": "记录购买", "Check recorded prices": "检查已记录的价格",
    "Current price": "当前价格", "Difference": "差价", "Deadline": "截止日期", "Draft": "草稿", "No purchases recorded.": "暂无购买记录。",
    "Record an outcome yourself": "手动记录结果", "Use POST /api/price-protection/{deal_id}/status with a status of filed, approved, denied, expired or watching. Recording filed never submits a claim to a merchant.": "通过 POST /api/price-protection/{deal_id}/status 记录 filed、approved、denied、expired 或 watching 状态。记录 filed 仅表示已提交，不会替你向商家申请。",
    "Manual only: review and copy the draft yourself; megadeal never submits a claim or contacts a merchant.": "仅限手动操作：请自行审核并复制草稿，megadeal 不会提交申请或联系商家。",
    "Seed dates are offline specification-review dates unless a record explicitly states a live official-page check. No current availability is promised.": "除非记录明确注明已在线核对官方页面，种子日期仅表示离线规格审核日期，不保证当前仍可领取。",
    "Catalog search": "搜索资源目录", "Estate ledger": "域名与证书账本", "All verticals": "全部专题",
    "Offline specification review is not live verification. Entries older than 365 days are stale — re-verify before trusting. Manual claims only.": "离线规格审核不等于在线核验。超过 365 天的条目已陈旧，使用前请重新核实。仅支持手动领取。",
    "Free domains are often short-lived and may be reclaimed. A 365-day registration is not a lifetime promise. Renewal: 120-day window where the program supports it; confirm eligibility manually. DNS absence does not prove registration availability.": "免费域名往往期限较短，也可能被收回。365 天注册期不代表终身有效；支持续期的项目可能提供 120 天窗口，资格须手动确认。没有 DNS 记录不代表可以注册。",
    "Watch → forecast deletion → alert → acquire manually": "监测 → 预测删除时间 → 提醒 → 手动获取",
    "Check status (not recommendations)": "检查状态（不构成推荐）",
    "Published recommendations below include only providers whose latest recorded check passed within the last 30 days. A check that did not run is not checked. Stability = passed checks / total checks in 30 days; works-with claims cover only tested endpoints.": "下方仅展示最近一次记录的检查在 30 天内通过的提供方。未执行的检查仍标为未检查。稳定性为 30 天内通过次数除以检查总次数；兼容性结论仅适用于实际测试的端点。",
    ": claim → panel": "：领取 → 管理面板", "Manage with panel": "打开管理面板", "Small static track sample": "小型静态曲目样本",
    "This is a metadata sample, not 100k tracks. Vanilla substring/subsequence search runs on-device without a CDN.": "这里展示少量元数据样本，并非十万首曲库。子串／子序列搜索在本机运行，不使用 CDN。",
    "Browse per-font metadata; no bulk redistribution. raFont daily dataset metadata is CC BY 4.0; individual font licenses differ. FONTLIBRARY Atom uses the shared feed parser.": "按字体查看元数据，不提供批量再分发。raFont 每日数据集的元数据采用 CC BY 4.0，各字体许可可能不同。FONTLIBRARY Atom 使用共用订阅解析器。",
    "subscribes to google/fonts;": "订阅 google/fonts；", "polls explicitly. Release webhooks are a notify-router extension, not a live receiver.": "仅在明确调用时拉取。版本 webhook 是通知路由扩展接口，未提供在线接收服务。",
    "Per-file LICENSE-MANIFEST.json (empty: no font downloads bundled)": "逐文件 LICENSE-MANIFEST.json（为空：未打包字体文件）",
    "Font utilities and editor": "字体工具与编辑器",
    "Read TTC tables locally with font_tools.parse_ttc. TTC packing and OTF↔TTF conversion are documented recipes; weight generation requires optional external FontTools + AFDKO tools. Counterpunch is a surveyed font editor, not a font; repository/license unverified.": "可用 font_tools.parse_ttc 在本地读取 TTC 表。TTC 打包、OTF↔TTF 转换仅提供操作说明；生成字重需要另行安装 FontTools 与 AFDKO。Counterpunch 是调研过的字体编辑器，并非字体，其仓库和许可尚未核验。",
    "Follow path_position and prerequisites; the 28-course sequence is an original suggested path in seven categories, not accreditation. University links and ZH tracks have not been live-verified. List licenses do not cover course content. awesome-courses is frozen since 2023-05-04, unlicensed and mostly old semesters.": "请按 path_position 及先修要求学习。28 门课程、七个分类是原创建议路线，不是学历认证。大学链接与中文路线未在线核验；列表许可不涵盖课程内容。awesome-courses 自 2023-05-04 冻结，未标许可且多为旧学期内容。",
    "Original practice": "原创练习", "Write your own questions and submit one Markdown/question change via PR. No copied examination content.": "请自行编写题目，每次通过 PR 提交一处 Markdown 或题目修改，不得复制考试内容。",
    "Answer:": "答案：", "Map-first: choose region/map_label and inspect eligible_regions (global or country codes). Student explores; provider submits; verifier checks. Gold verified badge requires verified_at and verified_by; other entries remain community.": "先按地区／map_label 浏览，再查看 eligible_regions（全球或国家代码）。学生查找、提供方投稿、审核人核验。金色核验标记要求同时有 verified_at 与 verified_by，其余保留社区标记。",
    "Stock-video datasets": "素材视频数据集",
    "Mixkit uses documented manual import. This batch’s API/feed-only policy takes precedence over the suggested HTML scrape. Pexels/Pixabay keys are optional; rows require an explicit per-asset rights review. These providers and Unsplash are never CC0.": "Mixkit 按文档手动导入；本轮仅使用 API／订阅源的规则优先于 HTML 抓取建议。Pexels／Pixabay 密钥可选，但每项素材均须明确审核权利。这些提供方及 Unsplash 均不能视作 CC0。",
    "Decide allowed licenses before search; record credits for every file. Own-storage previews use /media/previews/w_320,h_200,c_fit/path; previews must be generated locally, no hotlinking. Local library search imports references only, with zero telemetry; reverse geocoding stays off.": "先确定允许的许可再搜索，每个文件都要记录署名。自有存储预览使用 /media/previews/w_320,h_200,c_fit/path；须在本地生成，不得盗链。本地资料库仅导入引用，不采集遥测，反向地理编码保持关闭。",
    "Public domain in the USA does not imply worldwide rights. This self-hosted service promises no public instance.": "在美国进入公有领域不代表全球均可自由使用。本项目供自托管，不承诺公共服务实例。",
    "Catalog changes Atom": "目录变更 Atom 订阅",
    "Exported JSON can be browsed with no server backend; a static host is enough. Published records show cost, capabilities, versions, dates and exact provenance. No newsletter signup is implemented.": "导出的 JSON 可通过静态托管浏览，无需后端服务。已发布记录展示费用、能力、版本、日期及准确出处，未提供邮件订阅注册。",
    "Local only. Public RDAP/CT/DNS/TLS checks are explicit jobs, not uptime monitoring. No renew/buy/transfer/DNS edits. A failed check remains unverified.": "仅在本地运行。公共 RDAP／CT／DNS／TLS 检查须明确触发，不代表持续可用性监控。不执行续费、购买、转移或 DNS 修改。检查失败仍标为未核验。",
    "Could not save; please try again.": "保存失败，请重试。", "Could not save; check the supplied fields.": "保存失败，请检查填写的字段。",
    "Hide collected": "隐藏已收藏", "Newest": "最新", "Ending soon": "即将到期", "Load category": "加载分类",
    "Choose an exported category": "选择已导出的分类", "Entry": "条目", "Cost": "费用", "Last verified": "上次核验",
    "Pinned version": "固定版本", "License/terms": "许可证／条款", "Attribution": "署名", "Credit note": "署名说明",
    "Usage warning": "使用提示", "Catch / note": "限制／备注", "Capabilities": "能力", "Provenance": "出处", "On this device": "本机状态",
    "Collected state stays on this device; no account, server sync or email collection. Upcoming entries can be browsed before their start date.": "收藏状态仅保存在本机，无账号、服务端同步或邮箱收集。尚未开始的条目也可提前浏览。",
    " results (rendering up to 250)": " 条结果（最多显示 250 条）", "Untitled": "无标题", "Successor: ": "替代项目：",
    " · stale — re-verify before trusting": " · 已陈旧，使用前请重新核验", "unrecorded": "未记录", "unpinned": "未固定版本",
    "Provenance: ": "出处：", "not recorded": "未记录", "No live verification": "未在线核验", "Collected": "已收藏",
    "Mark as collected": "标为已收藏", "Chunk unavailable; previous data retained": "分块数据不可用，已保留之前的数据",
    "Static catalog": "静态资源目录", "Folder catalog": "文件夹资源目录",
}

_COPY.update({
    "megadeal watches and drafts; you file the claim yourself — nothing is ever auto-filed": "megadeal 仅监测并生成草稿，申请须由你手动提交，绝不自动提交。",
    "Chinese extension guide": "扩展中文说明", "English extension guide": "扩展英文说明",
    "ROI:": "收益备注：", "Preset must use version 1 and a rules array": "预设必须为版本 1，且包含规则数组",
    "Preset could not be imported; check JSON and version.": "预设导入失败，请检查 JSON 格式与版本。",
    "Free domains": "免费域名", "Verified-only proxy/VPN": "仅展示已核验的代理／VPN",
    "Free hosting": "免费托管", "Free fonts": "免费字体", "Open-access papers": "开放获取论文",
    "Free music": "免费音乐", "Free SSL/CDN": "免费 SSL／CDN", "Student benefits": "学生权益",
    "Education and certifications": "学习与认证", "Public-domain ebooks": "公有领域电子书",
    "Stock media": "素材资源", "Free cloud": "免费云服务",
    "Short-lived registrations, renewal rules and an expiry ledger; reclamation is possible.": "短期注册、续期规则与到期账本；域名可能被收回。",
    "Only a successful latest recorded HTTPS check is publishable; never checked is not passed.": "仅展示最近一次 HTTPS 检查通过的记录；未检查不等于通过。",
    "Claim, limits, panel and the catch in one flow.": "集中查看领取方法、额度、管理面板与附加限制。",
    "Per-font rights metadata, release watching, utilities and an on-device try-on panel.": "逐字体权利元数据、版本监测、工具与本机字体试用面板。",
    "Open-access indexes and lawful per-paper downloads; content licenses vary.": "开放获取索引与合法的逐篇下载；内容许可各不相同。",
    "A small legal sample, not a bulk collection. Every track retains credits.": "少量合法样本，不提供批量曲库。每首曲目均保留署名。",
    "Apply, monitor, renew and notify; manual operations only.": "申请、监测、续期与提醒；操作均须手动完成。",
    "Region-first benefits; community until a named verifier records evidence.": "优先按地区浏览权益；由具名审核人记录依据前，均标为社区记录。",
    "Markdown paths ordered by prerequisites, linked resources and original practice.": "按先修要求编排的 Markdown 路线、资源链接与原创练习。",
    "A curated sample, OPDS/Atom and a paginated public-domain catalog.": "精选样本、OPDS／Atom 订阅与分页公有领域目录。",
    "Open APIs and local-library search with a license decision before each asset search.": "公共 API 与本地资料库搜索；每次查找素材前先确定许可范围。",
    "Sample quota/trap records; not independently verified deep-dives.": "额度与限制的示例记录，未经独立深入核验。",
    "Provider": "提供方", "Variable only": "仅可变字体", "Family": "字体家族",
    "Installed/custom family": "已安装／自定义字体家族", "Custom font URL": "自定义字体链接", "Unit": "单位",
    "Optical sizing": "光学尺寸", "Ligatures": "连字", "OpenType tags (e.g. ss01 1, zero 1)": "OpenType 标签（例如 ss01 1, zero 1）",
    "Preview with overrides disabled": "停用覆盖规则预览", "Try on this page, export the decision": "在本页试用并导出排版方案",
    "Controls start from this specimen’s computed styles. Fonts load only when you choose Load specimen; Fontsource serves the files from the jsDelivr CDN, so no request is ever made to Google Fonts. Fontshare and installed/custom families require your reviewed path. No font binaries are bundled.": "控件初始值取自样本文字的计算样式。仅在你选择加载样本时下载字体；Fontsource 使用 jsDelivr CDN，不会向 Google Fonts 发起请求。Fontshare、已安装或自定义字体须由你审核路径。本项目未打包字体文件。",
    "Load specimen on demand": "按需加载字体样本", "Toggle favorite": "切换收藏", "Rule selector": "规则选择器",
    "Add top-priority rule": "添加最高优先级规则", "Enabled rules at the top take priority. Rules preview on this specimen only; review target selectors before exporting.": "已启用规则按从上到下的顺序生效。预览仅作用于本页样本，导出前请审核目标选择器。",
    "Undo": "撤销", "Redo": "重做", "Up to 80 snapshots; edits and favorites auto-save on this device only.": "最多保留 80 份快照，修改与收藏仅自动保存在本机。",
    "CSS + imports": "CSS 与导入语句", "Tailwind v4 tokens": "Tailwind v4 设计变量", "Coding-assistant prompt": "编程助手提示词",
    "Versioned preset JSON": "含版本的预设 JSON", "Export decision": "导出方案", "Import preset from text": "从文本导入预设",
    "Export / preset": "导出内容／预设",
    "Four possible surfaces: side panel, floating panel, browser extension, agent-driven. This release implements the in-page panel only. Agent rule: if there is no clean seam, hand over generated code with a reason instead of a broken partial apply.": "可行形式包括侧栏、浮动面板、浏览器扩展与智能体驱动；当前仅实现页内面板。无法完整应用时，应交付生成的代码并说明原因，不能只应用一部分。",
    "Move to top": "移至顶部", "Custom font could not load; review path and license.": "自定义字体加载失败，请核对路径与许可。",
    "Invalid font URL": "字体链接无效", "Use an installed font or a reviewed custom URL. Provider links are manual.": "请使用已安装字体或经审核的自定义链接，提供方链接需手动打开。",
    "Invalid preset version": "预设版本无效", "Invalid preset": "预设无效", "Font family required": "请指定字体家族",
    "Review selectors, paths, imports and licenses before publishing.": "发布前请审核选择器、路径、导入语句及许可。",
    "unknown": "未知", "unverified": "未核验",
    "Only prepare a draft. Copy and submit it yourself; megadeal never contacts the merchant or submits a claim.": "仅生成草稿，请自行复制并提交。megadeal 不会联系商家或提交申请。",
})

STRINGS = {key: {"en": key, "zh": value} for key, value in _COPY.items()}
STRINGS.update({
    "startup_about": {"zh": "megadeal — 本机公开福利与免费资源看板", "en": "megadeal — a local dashboard for public deals and freebies"},
    "startup_url": {"zh": "服务网址：{url}", "en": "Serving URL: {url}"},
    "startup_bind": {"zh": "绑定地址：{bind}", "en": "Bind address: {bind}"},
    "startup_polling": {"zh": "模式：拉取已开启", "en": "Mode: polling on"},
    "startup_ui_only": {"zh": "模式：仅界面（无后台拉取）", "en": "Mode: UI-only (no background polling)"},
    "startup_demo": {"zh": "模式：演示（仅界面，无拉取）", "en": "Mode: demo (UI-only, no polling)"},
    "startup_config": {"zh": "配置路径：{config}", "en": "Config path: {config}"},
    "startup_database": {"zh": "数据库路径：{database}", "en": "Database path: {database}"},
    "startup_demo_database": {"zh": "数据库：临时演示数据库", "en": "Database: temporary demo database"},
    "startup_language": {"zh": "默认界面语言：zh（浏览器可切换）；通知语言：{language}", "en": "Default UI language: zh (browser can override); notification language: {language}"},
    "demo_banner": {"zh": "演示模式 — 全部为示例数据，不是真实优惠", "en": "Demo mode — synthetic data, not real offers"},
    "demo_action_refused": {"zh": "演示模式仅支持浏览及记录示例领取／收藏，不进行拉取、外部操作或保存配置。", "en": "Demo mode supports browsing and sample claim/favorite flags only; polling, external actions and settings writes are disabled."},
    "checklist_title": {"zh": "首次使用清单", "en": "First-run checklist"},
    "checklist_help": {"zh": "在设置页添加来源与通知目标；在福利页记录手动领取。进度按实际配置与记录更新。", "en": "Add sources and notification targets in Settings; record a manual claim on Deals. Progress follows actual configuration and records."},
    "checklist_sources": {"zh": "添加一个来源", "en": "Add a source"},
    "checklist_claimed": {"zh": "记录一次领取", "en": "Claim a deal"},
    "checklist_notifications": {"zh": "设置通知", "en": "Set up notifications"},
    "checklist_done": {"zh": "已完成", "en": "Done"},
    "checklist_pending": {"zh": "待完成", "en": "To do"},
    "discount_rise": {"en": "Observed price rose before the advertised discount", "zh": "观测到价格在宣传折扣前上涨"},
    "discount_score": {"en": "Discount risk score {score} is at least 50", "zh": "折扣风险分为 {score}，达到或超过 50"},
    "discount_low": {"en": "Sale price {sale} exceeds vendor-disclosed 30-day low {low}", "zh": "促销价 {sale} 高于商家披露的 30 天最低价 {low}"},
    "discount_inflation": {"en": "List/recent price inflation is {percent}% above observed history", "zh": "标价／近期价格比已观测历史价格虚高 {percent}%"},
    "effort_unknown": {"en": "Claim effort is unknown: no friction signals recorded.", "zh": "领取耗时未知：尚未记录操作步骤。"},
    "effort_text": {"en": "This deal costs approximately {minutes} minutes: {details}.", "zh": "领取预计需要 {minutes} 分钟：{details}。"},
    "effort_none": {"en": "no recorded extra steps", "zh": "未记录额外步骤"},
    "effort_fields": {"en": "{count} form fields", "zh": "填写 {count} 个字段"},
    "effort_screens": {"en": "{count} screens", "zh": "完成 {count} 个页面"},
    "effort_card": {"en": "a card upfront", "zh": "预先提供银行卡"},
    "effort_name": {"en": "your real name", "zh": "提供真实姓名"},
    "effort_app": {"en": "an app installation", "zh": "安装应用"},
    "effort_phone": {"en": "phone verification", "zh": "手机验证"},
    "digest_best": {"en": "Today's best", "zh": "今日精选"},
    "digest_big": {"en": "Big stories", "zh": "重点福利"}, "digest_rest": {"en": "The rest", "zh": "其他福利"},
    "digest_title": {"en": "megadeal digest", "zh": "megadeal 福利摘要"},
    "digest_item": {"en": "{title} (score {score}) {url}", "zh": "{title}（评分 {score}）{url}"},
    "trial_warning": {"en": "Trial renewal warning", "zh": "试用续费提醒"},
    "trial_due": {"en": "{title} is due {date}. Review Keep/Cancel in My trials.", "zh": "{title} 将于 {date} 到期。请在“我的试用”中决定保留或取消。"},
    "test_title": {"en": "megadeal notification test", "zh": "megadeal 通知测试"},
    "test_message": {"en": "This is a real notification test.", "zh": "这是一条实际发送的测试通知。"},
    "language_setting": {"en": "Notification language", "zh": "通知语言"},
    "language_help": {"en": "Applies to new digests and reminders; queued messages keep their original language.", "zh": "用于新生成的摘要与提醒，已排队的消息保持原语言。"},
    "extension_zh_readme": {"en": "Chinese extension guide", "zh": "扩展中文说明"},
    "extension_en_readme": {"en": "English extension guide", "zh": "扩展英文说明"},
    "effort_heading": {"en": "Claim effort", "zh": "领取耗时"},
    "inbox_10min": {"en": "10min", "zh": "10 分钟"},
    "inbox_1h": {"en": "1h", "zh": "1 小时"}, "inbox_24h": {"en": "24h", "zh": "24 小时"},
    "source_down_title": {"en": "Source unavailable", "zh": "来源暂不可用"},
    "source_down_message": {"en": "{source} failed to fetch; other sources continue.", "zh": "{source} 拉取失败，其他来源继续运行。"},
    "ledger_reminder_title": {"en": "Cancel-by / trial reminder", "zh": "取消截止／试用提醒"},
    "ledger_reminder_message": {"en": "{title} — cancel by {date}. Review manually; no cancellation performed.", "zh": "{title}——最晚取消日期为 {date}。请手动审核，系统不会执行取消操作。"},
})

_VALUES = {
    "genuinely_free": "真正免费", "cheapest_ever": "历史低价", "usually_free": "通常免费", "suspicious": "可疑",
    "email_only": "仅需邮箱", "card_required": "需要银行卡", "phone_required": "需要手机号", "unknown": "未知",
    "free": "免费", "trial": "试用", "promo": "促销", "discount": "折扣", "giveaway": "赠送", "new": "新发现",
    "active": "有效", "expired": "已过期", "dead": "已失效", "kept": "已保留", "cancelled": "已取消",
    "no_disclosure": "未披露", "real_discount": "真实折扣", "inflated": "虚高折扣", "cheaper_recently": "近期曾更便宜",
    "not_checked": "未检查", "fresh": "近期观测", "stale": "已陈旧", "no_data": "暂无数据", "unverified": "未核验",
    "permanent": "长期", "renewable": "可续期", "one-time": "一次性", "local": "本地",
    "daily": "每日", "weekly": "每周", "monthly": "每月", "rules": "规则评分", "llm": "模型辅助评分",
    "base": "基础分", "method": "领取方式", "category": "分类", "recency": "时效", "title_signal": "标题信号",
    "long_title_penalty": "长标题扣分", "llm_review": "模型复核", "trial_end": "试用截止日期", "renewal_date": "续费日期",
    "price_after": "到期后价格", "currency": "币种", "email_used": "使用的邮箱", "cancel_url": "取消说明链接",
    "usage_manual": "使用说明", "roi_note": "收益备注", "inbox_provider": "临时邮箱提供方", "inbox_address": "临时邮箱地址",
    "inbox_auto_destroy": "自动销毁邮箱", "inbox_expiry_tier": "临时邮箱有效期", "inbox_visibility": "临时邮箱可见范围",
    "id": "记录 ID", "title": "标题", "url": "链接", "canonical_url": "规范链接", "source": "来源", "score": "评分",
    "summary": "简介", "raw": "原始片段", "published_at": "发布时间", "fetched_at": "抓取时间", "last_seen_at": "最后发现时间",
    "status": "状态", "claimed": "领取状态", "favorite": "收藏状态", "score_breakdown": "评分明细", "fraud_score": "折扣风险分",
    "verdict": "判定", "requirement": "领取要求", "verified_at": "核验时间", "evidence": "证据", "evidence_json": "证据原始 JSON",
    "clean_url": "净化链接", "canonical_key": "规范键", "source_item_id": "来源条目 ID", "valid_from": "生效时间", "valid_until": "失效时间",
    "verdict_json": "判定原始 JSON", "fingerprint": "指纹", "price": "价格", "provider": "提供方", "kind": "类型",
    "career_path": "学习路线", "license": "许可证", "public": "公开", "private": "私有", "claimable": "可申请",
    "watching": "监测中", "filed": "已提交", "approved": "已批准", "denied": "已拒绝", "verified": "已核验", "community": "社区记录",
    "expired or inactive": "已过期或无效", "below score": "低于评分门槛", "non-email-only": "并非仅需邮箱",
    "duplicate": "重复条目", "quiet hours": "免打扰时段", "over cap": "超过条数上限", "no matching section filters": "不符合任何摘要分组条件",
    "period": "计费周期", "traffic_gb": "流量（GB）", "region": "地区", "yearly": "每年", "quarterly": "每季",
    "one_time": "一次性", "unavailable": "暂无数据", "no observations": "暂无观测", "paid": "付费",
    "weight": "字重", "size": "字号", "line_height": "行高", "spacing": "字距", "width": "字宽", "roundness": "圆角程度", "opsz": "光学尺寸轴",
    "not_supplied": "未提供",
    "real_name_required": "需要实名", "lottery": "抽奖", "conditional": "附条件",
    "commercial": "商业付费", "freemium": "基础免费", "published": "已发布", "upcoming": "即将开始",
    "archived": "已归档", "rejected": "已拒绝", "pending": "待审核",
}
STRINGS.update({"value." + key: {"en": key, "zh": value} for key, value in _VALUES.items()})


def resolve_lang(query_lang=None, cookie_lang=None, accept_language=None):
    for value in (query_lang, cookie_lang):
        if value in ("zh", "en"):
            return value
    preferences = []
    for index, part in enumerate((accept_language or "").split(",")):
        segments = part.strip().lower().split(";")
        tag, quality = segments[0], 1.0
        try:
            for parameter in segments[1:]:
                if parameter.strip().startswith("q="):
                    quality = float(parameter.strip()[2:])
        except ValueError:
            continue
        if 0 < quality <= 1 and (tag.startswith("zh") or tag.startswith("en")):
            preferences.append((-quality, index, tag[:2]))
    return min(preferences)[2] if preferences else "zh"


def t(key, lang=None):
    entry = STRINGS[key]
    if not entry.get("en") or not entry.get("zh"):
        raise KeyError("Incomplete translation: " + key)
    return entry[lang or LANG.get()]


def label(value, lang=None):
    key = "value." + str(value)
    return t(key, lang) if key in STRINGS else value


_COPY_PATTERN = re.compile(r"(?<![A-Za-z0-9_/-])(?:" + "|".join(
    re.escape(key) for key in sorted(_COPY, key=len, reverse=True)) + r")(?![A-Za-z0-9_/-])")
_JS_STRING = re.compile(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*' ''', re.X)


def script(template, lang=None):
    language = lang or LANG.get()

    def replace(match):
        quoted = match.group(0)
        text = quoted[1:-1]
        return json.dumps(t(text, language), ensure_ascii=False) if text in _COPY else quoted

    translated = _JS_STRING.sub(replace, template)
    if "__MEGADEAL_LABELS__" in translated:
        values = {key: t("value." + key, language) for key in _VALUES}
        translated = translated.replace("__MEGADEAL_LABELS__", json.dumps(values, ensure_ascii=False).replace("<", "\\u003c"))
    return translated


@lru_cache(maxsize=2048)
def _template(template, language):
    sections = re.split(r"(<script\b[^>]*>|</script\s*>)", template, flags=re.I)
    in_script = False
    result = []
    for section in sections:
        if re.match(r"<script\b", section, re.I):
            in_script = True
            result.append(section)
        elif re.match(r"</script", section, re.I):
            in_script = False
            result.append(section)
        elif in_script:
            result.append(script(section, language))
        else:
            pieces = re.split(r"(<[^>]*>)", section)
            for index, piece in enumerate(pieces):
                if piece.startswith("<"):
                    pieces[index] = re.sub(r'((?:aria-label|placeholder|title)=)([\'"])(.*?)\2',
                                           lambda match: match[1] + match[2] + _COPY_PATTERN.sub(
                                               lambda word: t(word[0], language), match[3]) + match[2], piece)
                else:
                    pieces[index] = _COPY_PATTERN.sub(lambda match: t(match[0], language), piece)
            result.append("".join(pieces))
    return "".join(result)


def ui(template, lang=None):
    return _template(template, lang or LANG.get())


def stored_language(store=None, config=None):
    value = store.get_preference("language") if store is not None else None
    return resolve_lang(value, (config or {}).get("language"))


def reason_text(reason, lang=None):
    patterns = (
        (r"Observed price rose before the advertised discount", "discount_rise"),
        (r"Discount risk score (?P<score>[\d.]+) is at least 50", "discount_score"),
        (r"Sale price (?P<sale>[\d.eE+-]+) exceeds vendor-disclosed 30-day low (?P<low>[\d.eE+-]+)", "discount_low"),
        (r"List/recent price inflation is (?P<percent>[\d.]+)% above observed history", "discount_inflation"),
    )
    for pattern, key in patterns:
        matched = re.fullmatch(pattern, reason)
        if matched:
            return t(key, lang).format(**matched.groupdict())
    raise KeyError("Unknown verdict reason template")


def digest_section(title, lang):
    keys = {"Today's best": "digest_best", "Big stories": "digest_big", "The rest": "digest_rest"}
    for key in keys.values():
        if title in STRINGS[key].values():
            return t(key, lang)
    return title


def score_detail(text, lang=None):
    language = lang or LANG.get()
    if language == "en":
        return text
    exact = {
        "Base score for every valid deal": "每条有效福利的基础分",
        "One bonus for any digit, currency signal, percent sign or 折 in title": "标题含数字、币种符号、百分号或“折”时加分一次",
    }
    if text in exact:
        return exact[text]
    match = re.fullmatch(r"Acquisition method: (.+)", text)
    if match:
        return "领取方式：" + str(label(match[1], language))
    match = re.fullmatch(r"Category: (.+)", text)
    if match:
        return "分类：" + match[1]
    match = re.fullmatch(r"Publication: (.+); assessed at (.+)", text)
    if match:
        return "发布时间：" + match[1].replace("not supplied", "未提供") + "；评估时间：" + match[2]
    match = re.fullmatch(r"Title length (\d+); penalty above 80", text)
    if match:
        return "标题长度为 " + match[1] + "；超过 80 字符扣分"
    return text


def field_value(key, value):
    if key in {"method", "requirement", "verdict", "status"}:
        return label(value)
    if LANG.get() == "en" or key not in {"verdict_json", "score_breakdown"}:
        return value
    try:
        parsed = json.loads(value) if isinstance(value, str) else value
    except (TypeError, ValueError):
        return value
    if not isinstance(parsed, dict):
        return value
    if key == "verdict_json":
        parsed = {**parsed, "reasons": [reason_text(reason) for reason in parsed.get("reasons", [])]}
    else:
        parsed = {**parsed, "components": [{**row, "name": label(row["name"]), "detail": score_detail(row["detail"])}
                                           for row in parsed.get("components", [])]}
    return json.dumps(parsed, ensure_ascii=False)
