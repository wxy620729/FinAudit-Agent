from pathlib import Path
import csv
from modules.customer.rules import audit_customer_info

INPUT_PATH = Path("data/blind/customer_blind_inputs.csv")
OUTPUT_PATH = Path("outputs/customer_blind_predictions.csv")

def main():
    if not INPUT_PATH.exists():
        print("错误：未找到盲测输入：", INPUT_PATH)
        raise SystemExit(1)

    with INPUT_PATH.open("r",encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))

    results=[]
    for idx,row in enumerate(rows,1):
        result=audit_customer_info(
            occupation=row["occupation"],
            company=row["company"],
            address=row["address"],
        )
        actual_types=sorted({
            r.get("type","")
            for r in result.get("risks",[])
            if r.get("type")
        })
        results.append({
            "case_id":row["case_id"],
            "predicted_label":"abnormal" if result.get("result")!="pass" else "normal",
            "actual_risk_types":"|".join(actual_types),
            "overall_risk_level":result.get("overall_risk_level",""),
            "risk_count":result.get("risk_count",0),
        })
        if idx % 50 == 0:
            print(f"已完成 {idx}/{len(rows)}")

    OUTPUT_PATH.parent.mkdir(parents=True,exist_ok=True)
    with OUTPUT_PATH.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=results[0].keys())
        w.writeheader(); w.writerows(results)

    print("\n盲测预测完成。")
    print("预测文件：",OUTPUT_PATH)
    print("现在再运行 score_customer_blind.py 进行评分。")

if __name__=="__main__":
    main()
