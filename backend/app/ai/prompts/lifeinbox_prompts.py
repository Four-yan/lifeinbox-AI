ALLOWED_ITEM_TYPES = "bill | delivery | subscription | document | contract | appointment | todo | notification | other"
ALLOWED_PRIORITIES = "low | medium | high"
ALLOWED_RISK_LEVELS = "none | low | medium | high"


def classify_prompt(title: str, raw_content: str) -> str:
    return f"""
你是 LifeInbox AI 的生活事务分类器。
你必须只输出 JSON，不要输出解释，不要输出 Markdown。

任务：
1. 根据标题和原始内容判断生活事务类型。
2. item_type 只能从以下值中选择：{ALLOWED_ITEM_TYPES}

输出 JSON 结构：
{{
  "item_type": "bill | delivery | subscription | document | contract | appointment | todo | notification | other"
}}

标题：
{title}

原始内容：
<<<CONTENT
{raw_content}
CONTENT
""".strip()


def extract_prompt(title: str, raw_content: str, item_type: str | None = None) -> str:
    inferred_type = item_type or "other"
    return f"""
你是 LifeInbox AI 的生活事务信息提取助手。
请从内容中提取结构化字段，并且只输出 JSON，不要输出解释，不要输出 Markdown。

要求：
1. item_type 必须使用以下值之一：{ALLOWED_ITEM_TYPES}
2. priority 必须使用以下值之一：{ALLOWED_PRIORITIES}
3. risk_level 必须使用以下值之一：{ALLOWED_RISK_LEVELS}
4. summary 不超过 100 个汉字。
5. 无法确定的字段填 null。
6. 时间统一输出为 YYYY-MM-DD HH:mm:ss；如果只知道日期，不知道具体时间，默认使用 09:00:00。
7. 如果存在还款日、续费日、预约时间、证件到期日、取件时间等需要跟进的时间点，应设置 should_remind=true。
8. 优先使用旧枚举，不要输出未定义的新类型。

已知分类结果：
{inferred_type}

目标 JSON 结构：
{{
  "item_type": "bill | delivery | subscription | document | contract | appointment | todo | notification | other",
  "summary": "不超过100字的摘要",
  "priority": "low | medium | high",
  "entities": {{
    "amount": null,
    "currency": null,
    "merchant": null,
    "order_no": null,
    "tracking_no": null,
    "document_name": null,
    "person_name": null,
    "phone": null,
    "address": null,
    "occurred_at": null,
    "due_at": null
  }},
  "reminder": {{
    "should_remind": true,
    "remind_at": "YYYY-MM-DD HH:mm:ss 或 null",
    "reason": "提醒原因"
  }},
  "tags": ["标签1", "标签2"],
  "risk_level": "none | low | medium | high",
  "risk_reason": "风险原因"
}}

标题：
{title}

原始内容：
<<<CONTENT
{raw_content}
CONTENT
""".strip()
