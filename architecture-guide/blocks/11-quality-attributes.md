# 11 · 质量属性与非功能

> 何时读：讨论性能/可用性/安全/可维护性/伸缩等非功能需求，或做质量属性权衡时。
> 判据前缀：`AG-11-`

## 判据

- **AG-11-01** 质量属性（-ilities）是架构的核心产出之一：架构决策要对照明确的质量属性目标，不只对功能。
- **AG-11-02** 质量属性要**场景化**：写出「来源 → 刺激 → 制品 → 响应 → 响应度量」的质量属性场景，而不是"系统要高可用"。
- **AG-11-03** 用**效用树 / ATAM 式权衡**识别风险：列出优先级场景、架构取舍、风险/非风险、风险主题。
- **AG-11-04** 质量属性模型（ISO/IEC 25010，9 特性）：Functional Suitability · Performance Efficiency · Compatibility · Interaction Capability · Reliability · **Security**（confidentiality/integrity/non-repudiation/accountability/authenticity/resistance）· **Maintainability**（modularity/reusability/analysability/modifiability/testability）· **Flexibility**（adaptability/scalability/installability/replaceability）· **Safety**（operational constraint/risk identification/fail safe/hazard warning/safe integration）；**只选与项目相关的维度**，不做清单管理表演。
- **AG-11-05** **权衡显式化**：每个架构增强都有代价（性能 vs 可维护、解耦 vs 简单、安全 vs 易用）；决策记录要写清取舍与被牺牲的项。
- **AG-11-06** **安全最小项**：按 OWASP ASVS（当前 v5.0.0，2025-05-30）作为 Web 应用/服务安全验证要求的索引（条目按章节号如 `1.2.5` 引用）；高风险系统做威胁建模，按 **STRIDE** 六类威胁（Spoofing / Tampering / Repudiation / Information Disclosure / Denial of Service / Elevation of Privilege）逐项问「怎么发生、影响、如何缓解」。
- **AG-11-07** **性能**：先设定可验证的目标/度量；架构层面避免把性能问题拖入核心模型（见 `08`）；性能优化在边界/基础设施层做。
- **AG-11-08** **可用性/可靠性**：为关键路径定义 SLO（见 `12`）；失败处理/超时/重试/熔断按需选型，不作默认。
- **AG-11-09** 质量属性**按服务/模块分别定义**（不是全系统一刀切）：每个服务的领域关注点不同，其架构特性要求也不同；同步调用链上的服务需共享同一组运行时特性。
- **AG-11-10** 质量属性的变化会驱动架构演进——记录触发重新评估的条件（ADR 的 revisit 触发条件）。
- **AG-11-11** **ASVS 选级按风险**：L1≈20% 要求（最低/入门、第一层防护）→ L2≈50%（**多数应用应争取**，需 L1+L2≈70%）→ L3≈最终 30%（最高安全/纵深防御）；按应用敏感度与用户期望自定，从 L1 起步按需升级。
- **AG-11-12** **架构特性三准则**（Fundamentals Ch4）：非领域设计考量（不是功能需求，是 how/why 的成功标准）· 影响设计的结构性方面 · 对应用成功至关重要。**来源三途径**（Ch5）：domain concerns / requirements / implicit domain knowledge（显式 vs 隐式）；**不要强求所有干系人对特性排序达成一致**——多为徒劳。
- **AG-11-13** **风险分析**（Fundamentals Ch20）：用 **risk matrix**（影响 × 可能性，各 low/med/high）减少低/中/高风险的主观分类；用 **risk storming**（多角色识别＋达成共识）做架构风险评估；风险清单按优先级并带缓解措施建议（arc42 §11）。
- **AG-11-14** **Well-Architected 质量视角**（AWS/Azure/GCP WAF）：质量属性不止可用/可靠/性能/安全——**成本优化**与**可持续性**（AWS/GCP 6 支柱；Azure 5 支柱）以及**合规/隐私**（GCP）应作为一等维度按需纳入；AI/ML、Agentic AI 等跨支柱视角按场景补。
- **AG-11-15** **治理方式**（AWS WAF）：架构评审是**建设性对话而非审计**；分布式架构所有权靠**实践（共享标准/模式/参考架构/专家）+ 机制（自动化合规检查、fitness functions、IaC guardrails）**；演化式：决策尽量可逆、用数据验证、实验（canary/flag/A-B）、把架构当 living artifact。
- **AG-11-16** **云原生设计原则**（Azure Architecture Center，11 条）：核心＝Design for self-healing（retry/health/circuit breaker/bulkhead）· Make all things redundant · Minimize coordination（异步/最终一致/领域事件）· Design to scale out · Partition around limits；运营＝Design for operations（日志/分布式追踪/指标/自动化）· Use managed services · Use an identity service；战略＝Design for evolution（松耦合/封装领域知识/异步/版本化 API）· Build for the needs of business（RTO/SLA/SLO，按业务域建模）· **Failure Mode Analysis（FMA）**（设计阶段识别失败点、按风险/影响定恢复机制）。
- **AG-11-17** **安全架构成熟度**（OWASP SAMM v2.0）：5 业务功能/15 实践——设计（Threat Assessment / Security Requirements / **Secure Architecture**）· 验证（**Architecture Assessment** / Requirements-driven Testing / Security Testing）等；每实践 **3 个成熟度等级**；**自评**：现状→目标→路线图→指导；技术/过程无关、风险驱动、按需自定目标。

## 现实取舍与常见例外

- 小型内部工具：可维护性/交付速度常优先于高可用/高伸缩。
- 安全与质量属性落实的"深度"交给专项（如安全审计），本块只做架构层面最小判断。
- ISO 25010 标准的完整特征列表需按最新版确认（本 skill 只核验了部分，见来源）。

## 反面模式

- "我们的架构支持高并发、高可用、可扩展"——没有场景与度量。
- 为了"可扩展"做复杂抽象/分布式，实际用户量 100。
- 质量属性从未写进 ADR/声明，全靠口头。

## 来源

- 书：CH15（架构对运行的影响与维护成本）、CH16（运行/部署独立性）
- 权威源：SEI, *Architecture Tradeoff Analysis Method (ATAM)* — https://www.sei.cmu.edu/library/architecture-tradeoff-analysis-method-collection/ （效用树/场景/风险主题/9 步）
- 权威源：ISO/IEC 25010 质量模型（部分核验）— https://iso25000.com/index.php/en/iso-25000-standards/iso-25010
- 权威源：OWASP ASVS v5.0.0 — https://asvs.owasp.org/
- 权威源：Microsoft Azure Architecture Center, *Use Domain Analysis*（按服务定义架构特性）
- 权威源：STRIDE — Microsoft Threat Modeling Tool threats — https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats
- 权威源：Google SRE Book, *Service Level Objectives* — https://sre.google/sre-book/service-level-objectives/
- 权威源：OWASP ASVS 5.0 验证等级（L1/L2/L3）— https://github.com/OWASP/ASVS/blob/master/5.0/en/0x03-What-is-the-ASVS.md
- 权威源：ISO/IEC 25010 完整 9 特性 — https://iso25000.com/index.php/en/iso-25000-standards/iso-25010 （第 1 页 + `?start=5` 第 2 页）
- 权威源：Mark Richards & Neal Ford, *Fundamentals of Software Architecture* Ch4/Ch5/Ch20 — https://github.com/agung-ap/csi-book
- 权威源：AWS Well-Architected Framework — https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html ；Azure Well-Architected — https://learn.microsoft.com/en-us/azure/well-architected/pillars ；Google Cloud Architecture Framework — https://docs.cloud.google.com/architecture/framework
- 权威源：Azure Architecture Center, *Design Principles* — https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/
- 权威源：OWASP SAMM — https://owaspsamm.org/about/
