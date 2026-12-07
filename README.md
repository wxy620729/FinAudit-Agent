# FinAudit Agent — 证券业务办理智能审核系统

🏆 第五届中国研究生金融科技创新大赛 · 国家级三等奖（原参赛作品）

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)
![OpenCV](https://img.shields.io/badge/CV-OpenCV-red)
![Agent](https://img.shields.io/badge/Architecture-Rule--based%20Agent-orange)

## 项目简介

面向证券业务办理场景的研究原型，结合规则审核、传统计算机视觉与规则驱动的 Agent 动态路由，提供客户资料审核、视频异常识别、决策级风险融合、证据留存及报告生成。

## 系统架构

```mermaid
flowchart TD
    A[Web 前端] --> B[FastAPI]
    B --> C[视频审核]
    C --> D[Haar Cascade 与 Laplacian]
    D --> E[时序事件聚合与证据提取]
    E --> F[整单风险融合]
    B --> G[客户资料规则审核]
    G --> H[Agent 动态路由]
    H --> F
    F --> I[结构化报告与人工复核建议]
```

## 技术栈

Python、FastAPI、Uvicorn、HTML/CSS/JavaScript、OpenCV、NumPy、Pandas、Pydantic、ReportLab。

- 字典映射、正则表达式、关键词匹配、跨字段一致性校验。
- Haar Cascade 预训练人脸检测器、Laplacian 方差、视频抽帧与时序聚合。
- 规则驱动 Agent、决策级风险融合、JSON/PDF 报告。
- 大模型语义审核及企业核验仅预留 Provider 接口，默认未接入真实服务。

## 本地运行

建议 Python 3.11。在项目根目录执行：

### Windows（CMD）

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8001
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8001
```

打开：
- Web 界面：http://127.0.0.1:8001/ui/
- API 文档：http://127.0.0.1:8001/docs
- 健康检查：http://127.0.0.1:8001/health

请使用自行构造、获授权的测试视频和虚构客户资料。基础测试：`python -m pytest -q`。

## 历史竞赛实验结果

下表为原参赛版本的历史记录，并非本脱敏发布候选版的重新评测结果。

| 指标 | 结果 |
| --- | ---: |
| 合成盲测样本数 | 300 |
| Accuracy | 86.67% |
| Precision | 98.61% |
| Recall | 78.89% |
| F1 | 87.65% |
| FPR | 1.67% |
| 构造型测试视频数 | 25 |
| 视频级异常类型集合匹配准确率 | 100% |
| 视频平均 CPU 处理耗时 | 0.556 s |

以上指标不代表真实业务性能。历史汇总表见 `docs/evaluation_results/`。评估脚本位于 `tools/evaluation/`，原始样本未随此版本发布，需自行准备符合脚本格式的授权数据才能重新评测。

## 目录

- `app.py`：后端入口。
- `frontend/`：网页界面。
- `modules/`：资料审核、Agent、视频检测、风险融合与报告。
- `tests/`：基础接口测试。
- `tools/evaluation/`：通用评估脚本。
- `docs/evaluation_results/`：历史汇总指标。
- `outputs/`：本地运行输出，不提交客户信息或视频。

## 版本及安全说明

本仓库为参赛代码的脱敏展示候选版：移除比赛官方数据、历史客户记录、原始视频和截图、原始技术文档；部分示例值和规则映射已调整。依赖列表简化为直接依赖范围，启动地址限制为本机。此版本不保证复现原比赛指标。

仅用于本地技术演示。原型未实现生产级身份认证、权限控制和数据保护，输出目录可通过本地文件接口访问；不得处理真实客户敏感信息或直接部署为公网服务。项目代码及竞赛成果的公开发布须符合赛题、团队及第三方权利要求。
