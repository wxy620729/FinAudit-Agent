from pathlib import Path
import csv
from collections import defaultdict

PRED_PATH = Path("outputs/customer_blind_predictions.csv")
ANSWER_PATH = Path("data/evaluation/customer_blind_answer_key.csv")
DETAIL_PATH = Path("outputs/customer_blind_scored_details.csv")
SUMMARY_PATH = Path("outputs/customer_blind_summary.csv")

def safe_div(a,b):
    return a/b if b else 0.0

def parse_types(text):
    return {x.strip() for x in (text or "").split("|") if x.strip()}

def main():
    if not PRED_PATH.exists():
        print("错误：请先运行 predict_customer_blind.py")
        raise SystemExit(1)
    if not ANSWER_PATH.exists():
        print("错误：缺少盲测答案文件")
        raise SystemExit(1)

    with PRED_PATH.open("r",encoding="utf-8-sig",newline="") as f:
        preds={r["case_id"]:r for r in csv.DictReader(f)}
    with ANSWER_PATH.open("r",encoding="utf-8-sig",newline="") as f:
        answers=list(csv.DictReader(f))

    tp=fp=tn=fn=0
    abnormal_total=0
    type_match_count=0
    stats=defaultdict(lambda:{"total":0,"correct":0,"type_match":0})
    details=[]

    for ans in answers:
        cid=ans["case_id"]
        p=preds[cid]
        true_abn=(ans["label"]=="abnormal")
        pred_abn=(p["predicted_label"]=="abnormal")

        if true_abn:
            abnormal_total+=1
            if pred_abn: tp+=1
            else: fn+=1
        else:
            if pred_abn: fp+=1
            else: tn+=1

        expected=parse_types(ans["expected_risk_types"])
        actual=parse_types(p["actual_risk_types"])
        matched=expected & actual
        type_match = bool(matched) if true_abn else (not pred_abn)
        if true_abn and type_match:
            type_match_count+=1

        s=stats[ans["category"]]
        s["total"]+=1
        if true_abn==pred_abn: s["correct"]+=1
        if true_abn and type_match: s["type_match"]+=1

        details.append({
            "case_id":cid,
            "真实标签":ans["label"],
            "类别":ans["category"],
            "预测标签":p["predicted_label"],
            "期望风险类型":ans["expected_risk_types"],
            "实际风险类型":p["actual_risk_types"],
            "类型是否匹配":"是" if type_match else "否",
            "风险等级":p["overall_risk_level"],
            "风险数量":p["risk_count"],
        })

    acc=safe_div(tp+tn,tp+tn+fp+fn)
    pre=safe_div(tp,tp+fp)
    rec=safe_div(tp,tp+fn)
    f1=safe_div(2*pre*rec,pre+rec)
    spec=safe_div(tn,tn+fp)
    fpr=safe_div(fp,fp+tn)
    type_rate=safe_div(type_match_count,abnormal_total)

    DETAIL_PATH.parent.mkdir(parents=True,exist_ok=True)
    with DETAIL_PATH.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=details[0].keys()); w.writeheader(); w.writerows(details)

    summary=[
        {"指标":"样本总数","数值":len(answers)},
        {"指标":"TP","数值":tp},{"指标":"FP","数值":fp},
        {"指标":"TN","数值":tn},{"指标":"FN","数值":fn},
        {"指标":"Accuracy","数值":f"{acc:.4f}"},
        {"指标":"Precision","数值":f"{pre:.4f}"},
        {"指标":"Recall","数值":f"{rec:.4f}"},
        {"指标":"F1","数值":f"{f1:.4f}"},
        {"指标":"Specificity","数值":f"{spec:.4f}"},
        {"指标":"False Positive Rate","数值":f"{fpr:.4f}"},
        {"指标":"异常类型匹配率","数值":f"{type_rate:.4f}"},
    ]
    with SUMMARY_PATH.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["指标","数值"]); w.writeheader(); w.writerows(summary)

    print("="*72)
    print("冻结 rules.py v2 —— 300条盲测结果")
    print("="*72)
    print(f"TP={tp} FP={fp} TN={tn} FN={fn}")
    print(f"Accuracy           : {acc:.2%}")
    print(f"Precision          : {pre:.2%}")
    print(f"Recall             : {rec:.2%}")
    print(f"F1                 : {f1:.2%}")
    print(f"Specificity        : {spec:.2%}")
    print(f"False Positive Rate: {fpr:.2%}")
    print(f"异常类型匹配率     : {type_rate:.2%}")

    print("\n各类别：")
    for cat,s in stats.items():
        print(f"- {cat}: {s['total']}条，二分类正确率 {safe_div(s['correct'],s['total']):.2%}", end="")
        if cat not in ("正常","困难正常"):
            print(f"，目标类型匹配率 {safe_div(s['type_match'],s['total']):.2%}")
        else:
            print()

    print("\n详细结果：",DETAIL_PATH)
    print("汇总结果：",SUMMARY_PATH)

if __name__=="__main__":
    main()
