# FinAudit Agent — 证券业务办理智能审核系统

🏆 第五届中国研究生金融科技创新大赛 · 国家级三等奖

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)
![OpenCV](https://img.shields.io/badge/CV-OpenCV-red)
![Agent](https://img.shields.io/badge/Architecture-Agent-orange)

## 1. 项目简介 | Introduction

FinAudit Agent 是一套面向证券业务办理场景的智能审核系统，旨在解决传统人工审核效率低、审核标准不统一及潜在风险漏检等问题。

系统结合规则算法、计算机视觉与 Agent 动态路由机制，实现客户资料审核、视频异常检测、多源风险融合及自动化审核报告生成。

## 2. 技术栈 | Tech Stack

| 模块 | 技术 |
| --- | --- |
| 编程语言 | Python |
| 后端框架 | FastAPI、Uvicorn |
| 前端开发 | HTML、CSS、JavaScript |
| 计算机视觉 | OpenCV |
| 数据处理 | NumPy、Pandas |
| 人脸检测 | Haar Cascade |
| 模糊度检测 | Variance of Laplacian |
| 智能决策 | Rule-based Agent |
| 报告生成 | JSON、PDF |

## 3. 系统架构 | Architecture

```mermaid
flowchart TD
    A[Web前端] --> B[FastAPI后端]
    B --> C[客户资料审核]
    B --> D[视频异常检测]
    C --> E[规则审核与一致性校验]
    E --> F[Agent动态路由]
    D --> G[Haar Cascade人脸检测]
    D --> H[Laplacian模糊度检测]
    G --> I[时序事件聚合]
    H --> I
    F --> J[整单风险融合]
    I --> J
    J --> K[结构化审核报告]
    K --> L[结果展示与人工复核]
```

## 4. 核心功能 | Features

- 客户资料规范性审核
- 跨字段一致性校验
- Agent动态审核路由
- 无人脸及多人出镜检测
- 人脸模糊度检测
- 视频时序异常事件聚合
- 异常时间定位与证据留存
- 多源风险融合与分级
- 可视化审核及PDF报告生成

## 5. 实验结果 | Experimental Results

### 客户资料审核

构建200条合成开发样本和300条独立合成盲测样本，通过规则迭代优化审核性能。

| Metric | Result |
| --- | ---: |
| 开发集初始准确率 | 59.50% |
| 开发集优化后准确率 | 96.00% |
| Blind Test Accuracy | 86.67% |
| Precision | 98.61% |
| Recall | 78.89% |
| F1-score | 87.65% |
| False Positive Rate | 1.67% |

### 视频异常检测

| Metric | Result |
| --- | ---: |
| 构造型测试视频 | 25 |
| 视频级异常类型匹配准确率 | 100% |
| 平均CPU处理耗时 | 0.556s |

以上结果基于合成样本及构造型测试视频，不代表真实生产环境中的审核性能。

## 6. 项目亮点 | Highlights

- 基于规则驱动的Agent动态路由，实现差异化审核。
- 结合传统计算机视觉与时序事件聚合，实现轻量化视频异常检测。
- 采用决策级风险融合，提高审核结果的可解释性与可追溯性。
- 完成前后端系统开发、实验验证及竞赛平台部署。

## 7. 后续优化 | Future Work

- 接入大语言模型语义审核服务
- 接入企业信息核验接口
- 优化复杂场景下的人脸检测性能
- 扩展真实业务场景下的实验验证
- 完善数据安全与权限管理机制

## 8. 项目说明 | Disclaimer

本项目为金融科技竞赛研究原型，仅用于技术研究与学习交流，不作为实际证券业务的自动审批依据。

公开版本不包含未经授权的竞赛数据、客户隐私信息及敏感业务资料。
