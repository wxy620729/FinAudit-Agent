import re


PLACE_ALIAS_MAP = {"首都": "北京"}


OCCUPATION_MAP = {"做文员": "行政文员", "在校念书": "学生"}


COMPANY_ALIAS_MAP = {}


VALID_COMPANY_SUFFIXES = (
    "股份有限公司",
    "有限责任公司",
    "有限公司",
    "集团有限公司",
    "集团",
    "分公司",
    "分行",
    "支行",
    "银行",
    "证券",
    "学校",
    "中学",
    "小学",
    "大学",
    "学院",
    "医院",
    "研究院",
    "研究所",
    "事务所",
    "中心",
    "政府",
    "委员会",
    "管理局",
    "公安局",
    "派出所",
    "服务中心",
)


# 只做“疑似错别字”提示，不直接断言单位一定不存在。
COMMON_COMPANY_TYPO_PATTERNS = {"有限公同": "有限公司"}


# 明显具有截断特征的单位结尾。
TRUNCATED_COMPANY_ENDINGS = ("有限", "股份", "集团公")


def _make_risk(
    risk_type,
    level,
    message,
    suggestion,
    confidence,
    original_value=None,
    normalized_value=None,
):
    risk = {
        "type": risk_type,
        "level": level,
        "message": message,
        "suggestion": suggestion,
        "confidence": confidence,
    }

    if original_value is not None:
        risk["original_value"] = original_value

    if normalized_value is not None:
        risk["normalized_value"] = normalized_value

    return risk


def check_address(address: str):
    risks = []
    address = (address or "").strip()

    if not address:
        return [
            _make_risk(
                "address_empty",
                "high",
                "联系地址为空",
                "请填写完整联系地址",
                1.0,
            )
        ]

    # 1. 明确已知的非标准地名
    for alias, standard in PLACE_ALIAS_MAP.items():
        if alias in address:
            risks.append(
                _make_risk(
                    "nonstandard_place_name",
                    "medium",
                    f"地址中包含非标准地名“{alias}”",
                    f"建议将“{alias}”规范为“{standard}”",
                    0.98,
                    original_value=address,
                    normalized_value=address.replace(alias, standard),
                )
            )
            break

    # 2. 泛化：地址详细程度较高，但“区/县”前没有规范的“市”层级，
    # 且开头存在2-4个汉字地名片段，提示可能是城市别称或行政层级缺失。
    # 只做疑似提示，避免直接断言。
    if (
        "市" not in address
        and any(x in address for x in ("区", "县"))
        and any(x in address for x in ("路", "街", "大道", "巷"))
        and not any(r["type"] == "nonstandard_place_name" for r in risks)
    ):
        m = re.match(r"^([\u4e00-\u9fff]{2,4})(?=[\u4e00-\u9fff]{2,5}(?:区|县))", address)
        if m:
            prefix = m.group(1)
            risks.append(
                _make_risk(
                    "nonstandard_place_name",
                    "low",
                    f"地址开头“{prefix}”未采用标准“XX市”行政区划形式，可能为城市别称或省略写法",
                    "建议使用标准省/市/区县名称重新填写，并结合行政区划库核验",
                    0.72,
                    original_value=address,
                )
            )

    # 3. 行政层级顺序
    city_index = address.find("市")
    district_positions = [
        p for p in (address.find("区"), address.find("县"))
        if p != -1
    ]

    if city_index != -1 and district_positions:
        district_index = min(district_positions)
        if district_index < city_index:
            risks.append(
                _make_risk(
                    "address_hierarchy_error",
                    "high",
                    "地址行政区划层级顺序可能存在异常",
                    "建议按照“省/自治区 → 市 → 区/县 → 街道 → 门牌号”的顺序填写",
                    0.97,
                    original_value=address,
                )
            )

    # 4. 地址过短
    if len(address) < 8:
        risks.append(
            _make_risk(
                "address_incomplete",
                "medium",
                "联系地址可能不完整",
                "请补充省、市、区/县、街道及详细门牌信息",
                0.95,
                original_value=address,
            )
        )

    has_district = any(x in address for x in ("区", "县", "旗"))
    if not has_district:
        risks.append(
            _make_risk(
                "address_missing_district",
                "medium",
                "地址可能缺少区、县等行政区划信息",
                "建议补充区/县等行政区划层级",
                0.88,
                original_value=address,
            )
        )

    detail_keywords = (
        "路", "街", "巷", "道", "大道",
        "村", "镇", "乡", "小区", "社区",
    )
    if not any(x in address for x in detail_keywords):
        risks.append(
            _make_risk(
                "address_missing_detail",
                "medium",
                "地址缺少街道、道路或其他详细地址要素",
                "建议补充街道、道路、小区或具体位置",
                0.86,
                original_value=address,
            )
        )

    if not re.search(r"\d", address):
        risks.append(
            _make_risk(
                "address_missing_number",
                "low",
                "地址中未发现门牌号等数字信息",
                "如实际存在门牌号，建议补充详细门牌信息",
                0.75,
                original_value=address,
            )
        )

    return risks


def check_occupation(occupation: str):
    risks = []
    occupation = (occupation or "").strip()

    if not occupation:
        return [
            _make_risk(
                "occupation_empty",
                "high",
                "职业信息为空",
                "请补充职业信息",
                1.0,
            )
        ]

    # 1. 明确映射
    if occupation in OCCUPATION_MAP:
        normalized = OCCUPATION_MAP[occupation]
        risks.append(
            _make_risk(
                "occupation_nonstandard",
                "medium",
                f"职业“{occupation}”属于口语化或非标准表述",
                f"建议进一步确认并规范为“{normalized}”",
                0.94,
                original_value=occupation,
                normalized_value=normalized,
            )
        )
        return risks

    # 2. 泛化：典型口语表达
    colloquial_patterns = (
        r"^做.+的$",
        r"^干.+的$",
        r"^跑.+的$",
        r"^开.+的$",
        r"^送.+的$",
        r"^搞.+的$",
        r"^写.+的$",
        r"^看.+的$",
    )

    if any(re.match(pattern, occupation) for pattern in colloquial_patterns):
        risks.append(
            _make_risk(
                "occupation_nonstandard",
                "medium",
                f"职业“{occupation}”属于口语化描述",
                "建议转换为标准职业分类名称",
                0.88,
                original_value=occupation,
            )
        )
        return risks

    # 3. 状态型/就业方式型表述，不是稳定的标准职业名称
    state_keywords = (
        "在读",
        "全职带娃",
        "临时",
        "自由接单",
        "自己开店",
        "工地",
        "务农",
        "退休",
        "没上班",
        "没工作",
        "待业",
        "直播",
        "网店",
        "码农",
    )

    if any(keyword in occupation for keyword in state_keywords):
        risks.append(
            _make_risk(
                "occupation_nonstandard",
                "medium",
                f"职业“{occupation}”可能属于就业状态、口语称谓或非标准职业名称",
                "建议依据职业分类标准进一步规范，并在存在歧义时人工确认",
                0.84,
                original_value=occupation,
            )
        )

    return risks


def check_company(company: str):
    risks = []
    company = (company or "").strip()

    if not company:
        return [
            _make_risk(
                "company_empty",
                "high",
                "工作单位为空",
                "请补充工作单位信息；无工作单位时应按业务规则规范填写",
                1.0,
            )
        ]

    # 1. 已知简称
    if company in COMPANY_ALIAS_MAP:
        normalized = COMPANY_ALIAS_MAP[company]
        risks.append(
            _make_risk(
                "company_nonstandard",
                "medium",
                f"工作单位“{company}”疑似使用简称",
                f"建议规范填写完整单位名称“{normalized}”",
                0.95,
                original_value=company,
                normalized_value=normalized,
            )
        )
        return risks

    # 2. 明显过短
    if len(company) <= 4:
        risks.append(
            _make_risk(
                "company_name_suspicious",
                "medium",
                "工作单位名称过短，可能存在简称、错字或信息不完整",
                "建议结合企业工商信息进一步核验完整单位名称",
                0.82,
                original_value=company,
            )
        )
        return risks

    # 3. 疑似常见错别字
    for wrong, right in COMMON_COMPANY_TYPO_PATTERNS.items():
        if wrong in company:
            risks.append(
                _make_risk(
                    "company_nonstandard",
                    "medium",
                    f"工作单位名称中“{wrong}”疑似存在错别字",
                    f"建议核验是否应为“{right}”，并通过企业工商信息确认正式名称",
                    0.83,
                    original_value=company,
                    normalized_value=company.replace(wrong, right),
                )
            )
            return risks

    # 4. 明显截断结尾
    if company.endswith(TRUNCATED_COMPANY_ENDINGS):
        risks.append(
            _make_risk(
                "company_name_suspicious",
                "medium",
                "工作单位名称疑似被截断或填写不完整",
                "建议补充完整单位全称并通过工商信息核验",
                0.84,
                original_value=company,
            )
        )
        return risks

    # 5. 一般机构名称完整性
    if not company.endswith(VALID_COMPANY_SUFFIXES):
        risks.append(
            _make_risk(
                "company_name_suspicious",
                "low",
                "工作单位名称未发现常见完整机构后缀，可能为简称或不完整名称",
                "建议通过企业/机构信息库核验正式全称",
                0.68,
                original_value=company,
            )
        )

    return risks


def _contains_any(text, keywords):
    return any(keyword in text for keyword in keywords)


def check_cross_field_logic(
    occupation: str,
    company: str,
    address: str,
):
    """
    只对高信号职业做“疑似冲突”提示。
    所有结果均建议进一步查询企业经营范围或人工复核，
    不把规则判断当作事实性结论。
    """
    risks = []

    occupation = (occupation or "").strip()
    company = (company or "").strip()

    if not occupation or not company:
        return risks

    # 学生 + 普通企业
    if occupation in ("学生", "上学") and _contains_any(
        company,
        ("有限公司", "股份有限公司", "集团", "科技", "商贸"),
    ):
        risks.append(
            _make_risk(
                "occupation_company_conflict",
                "medium",
                "职业为学生，但填写了企业工作单位，存在潜在逻辑冲突",
                "建议确认该单位是否为实习/兼职单位，或职业字段是否填写错误",
                0.78,
            )
        )
        return risks

    # 待业/退休 + 在职企业单位
    if _contains_any(occupation, ("待业", "无业", "退休")) and _contains_any(
        company,
        ("有限公司", "股份有限公司", "集团", "银行", "证券"),
    ):
        risks.append(
            _make_risk(
                "occupation_company_conflict",
                "medium",
                "职业状态与当前填写工作单位之间存在潜在不一致",
                "建议确认是否仍在职、返聘、兼职或单位字段未更新",
                0.76,
            )
        )
        return risks

    # 教师
    if occupation == "教师":
        clearly_non_education = (
            "种业", "种子", "农资", "汽车维修", "汽车销售",
            "建筑工程", "物流", "餐饮", "美容美发",
        )
        if _contains_any(company, clearly_non_education):
            risks.append(
                _make_risk(
                    "occupation_company_conflict",
                    "medium",
                    "教师职业与当前单位行业属性可能不一致",
                    "建议查询单位经营范围并人工确认职业信息",
                    0.80,
                )
            )
            return risks

    # 医生 / 护士
    if occupation in ("医生", "护士"):
        clearly_non_medical = (
            "律师事务所", "汽车销售", "广告传媒",
            "证券", "餐饮", "美容美发",
        )
        if _contains_any(company, clearly_non_medical):
            risks.append(
                _make_risk(
                    "occupation_company_conflict",
                    "medium",
                    f"{occupation}职业与当前单位行业属性可能不一致",
                    "建议核验单位性质、岗位信息及客户职业填写",
                    0.79,
                )
            )
            return risks

    # 律师
    if occupation == "律师" and _contains_any(
        company,
        ("医院", "幼儿园", "小学", "中学", "餐饮", "汽车"),
    ):
        risks.append(
            _make_risk(
                "occupation_company_conflict",
                "medium",
                "律师职业与当前单位类型可能不一致",
                "建议核验是否为法务岗位或职业/单位字段填写错误",
                0.78,
            )
        )
        return risks

    # 银行客户经理
    if occupation == "银行客户经理" and _contains_any(
        company,
        ("餐饮", "建筑设计", "美容美发", "物流", "汽车"),
    ):
        risks.append(
            _make_risk(
                "occupation_company_conflict",
                "medium",
                "银行客户经理职业与当前单位行业属性可能不一致",
                "建议进一步核验单位及岗位信息",
                0.78,
            )
        )
        return risks

    # 公务员
    if occupation == "公务员":
        government_keywords = (
            "政府", "政务", "局", "委", "办", "公安", "法院", "检察院",
        )
        commercial_keywords = (
            "有限公司", "股份有限公司", "集团", "电商", "娱乐", "商贸",
        )

        if (
            _contains_any(company, commercial_keywords)
            and not _contains_any(company, government_keywords)
        ):
            risks.append(
                _make_risk(
                    "occupation_company_conflict",
                    "medium",
                    "公务员职业与商业企业单位之间存在潜在逻辑不一致",
                    "建议人工核验职业状态和工作单位",
                    0.77,
                )
            )

    return risks


def audit_customer_info(
    occupation: str,
    company: str,
    address: str,
):
    risks = []

    risks.extend(check_address(address))
    risks.extend(check_occupation(occupation))
    risks.extend(check_company(company))
    risks.extend(
        check_cross_field_logic(
            occupation=occupation,
            company=company,
            address=address,
        )
    )

    result = "manual_review" if risks else "pass"

    high_count = sum(1 for risk in risks if risk["level"] == "high")
    medium_count = sum(1 for risk in risks if risk["level"] == "medium")
    low_count = sum(1 for risk in risks if risk["level"] == "low")

    if high_count > 0:
        overall_risk_level = "high"
    elif medium_count > 0:
        overall_risk_level = "medium"
    elif low_count > 0:
        overall_risk_level = "low"
    else:
        overall_risk_level = "none"

    return {
        "result": result,
        "overall_risk_level": overall_risk_level,
        "risk_count": len(risks),
        "risk_summary": {
            "high": high_count,
            "medium": medium_count,
            "low": low_count,
        },
        "risks": risks,
    }
