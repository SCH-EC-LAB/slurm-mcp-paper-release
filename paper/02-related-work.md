## II. Related Work

**GPU cluster measurement.** Measurement is dominated by large systems. Jeon et al. analyze a multi-tenant cluster over two months and report that 47.7 percent of the cycles of in-use GPUs were idle, an estimate the authors describe as an upper bound [12]. Weng et al. characterize a production cluster of more than 6,000 GPUs and report low utilization, long queueing delays, hard-to-schedule tasks that demand high-end GPUs, and a potential CPU bottleneck [13]. A measurement across 54 campus GPU nodes over two months finds average utilization below 35 percent and attributes it to temporal mismatches between availability and demand, as reported in the preprint (arXiv:2605.28872) of [14]. Other work examines what the counters mean: the utilization figure from nvidia-smi records only whether a kernel is active, so one study descends to SM utilization, achieved occupancy, and pipe utilization [15]. Further studies address execution-idle energy [16], utilization in HPC workloads [17], and underutilization in research clusters [18]. Schedulers built for deep-learning clusters, such as Gandiva [19] and Tiresias [20], and a characterization of deep-learning workloads in GPU datacenters [21] likewise target scales far above ours. We use these findings as background. We add a small multi-tenant cluster, which these traces underrepresent, and an audit of the placement decisions of a tool that agents call.

**GPU sharing and interference.** Sharing a card between jobs is the obvious response to low utilization, but interference limits it. In the microbenchmarks of [15], two kernels at 6.25 percent achieved occupancy each still saw their latency rise by 1.73 times, and L2 cache interference slowed kernels by up to 2.15 times. Interference arises in shared resources such as the L2 cache, not in capacity, so spare framebuffer and low occupancy do not show that co-location is safe.

**Scheduling from a copy of cluster state.** Cluster managers have long had to place work using a view of the cluster that can change before the placement takes effect. Mesos offers resources to the frameworks that schedule on it [22]. Omega gives each scheduler a private, frequently updated copy of cell state and detects conflicts when a decision is committed, using optimistic concurrency control [10], and the lineage from Borg to Kubernetes carries these ideas into current systems [23], [24]. The Kubernetes scheduler records a pod as assumed in its own cache before the binding is confirmed [25]. Sparrow reports a race in which several schedulers place tasks on a worker that appears lightly loaded, and it defers assignment until the worker is ready [11]. Recent work in Cluster Computing tests a scheduler's robustness to delayed and noisy resource reports [26] and names telemetry freshness as a limit of a multi-cluster scheduler [27]. The race we study in Sections III-B and IV-B is a problem of this kind, a gap between check and use [28], but it sits outside the scheduler: Slurm resolves contention among jobs, and what goes wrong is a tool's choice of partition made from a snapshot. Our contribution there is a measurement of that gap in the tool's path, not a new mechanism.

**LLM agents for HPC and their security.** LLM agents are entering HPC from three directions. One work proposes and evaluates a ReAct-style agent for multi-objective HPC scheduling [4], and another builds a retrieval-based assistant for HPC support [5]. A third line studies risk. Li defines a threat model for LLM agents acting under user credentials in HPC, lists authentication, scheduler accounting, and per-agent logging as controls that already exist, and names intent as the remaining gap [3]. The paper ends with a research agenda and a plan for a benchmark, and it reports no experiments. General agent benchmarks evaluate tool use on synthetic or repository tasks [6], [7], [8], typically with a reason-then-act loop [29]. Studies of MCP survey its landscape and security threats [30] and report exploits through MCP-connected models [31], and content returned to an agent is a known injection channel [32]. PentestMCP connects a multi-agent penetration-testing system to its tools through MCP [33]. None of these audits scheduler-facing decisions against hardware ground truth. In reporting, we follow a recent trace-driven autoscaling study in Cluster Computing that gives paired bootstrap intervals and states null results as findings [34].

**Open-source Slurm MCP servers.** Open-source MCP servers for Slurm are already common: as of October 6, 2026, we found 242 distinct public projects whose MCP tools query or operate Slurm, and 23 more that only generate scripts or simulate it [9]. Some choose a GPU type or partition from live availability and fall back on rejection. Some bind a preview to a plan hash or one-time token and require it at submission. Two, mdanh-bio/codex-genbio-remote and AIRI-Institute/CSSlib, re-query scheduler capacity just before submitting. Some report evaluations, but none evaluates placement decisions against hardware ground truth on a production cluster. Six read both Slurm's GPU allocation and GPU telemetry, but to reclaim idle allocations, check devices inside a job, account for waste, or display state. Among the 1,080 repositories we inspected, none reconciles cluster-wide GRES accounting with GPU telemetry to decide availability before submission. Our server does, yet on our cluster a kernel policy makes that check rarely decisive, so we claim the measurement, not the server. MCP-Universe supplies tasks and real MCP servers for agent evaluation [6]; we use its agent and evaluator harness, not its tasks, for a zero-submission controlled comparison on 40 tasks written for our cluster. AOBench is a trace-driven, role-aware benchmark for agent operations [35]. The hpc-bridge project, which connects coding agents to HPC through Globus Compute, reports an ablation that removes its skill document while keeping its tools [36]. Neither is a precedent for our with-and-without-tool comparison.

**Cluster tooling.** Cluster tooling such as Determined [37], SkyPilot [38], dstack [39], and Open OnDemand [40] serves people and pipelines. Determined is an open-source training platform whose repository has seen no commit since March 2025, and Open OnDemand is a web portal for HPC centers. SkyPilot and dstack now state agent support in their documentation: a SkyPilot Skill for Claude Code and Codex, and AI agents that submit workloads to dstack. These tools accept agent-issued submissions, but, as far as their documentation shows, they do not audit placement decisions against hardware ground truth.

**Trust in automation.** Dietvorst, Simmons, and Massey show in five studies that people lose confidence in an algorithm faster after seeing it err than in a human making the same error, even after seeing it outperform the human [41]. Parasuraman and Riley separate the appropriate use of automation from its misuse and disuse [42]. Neither concerns a deployed tool. Our case report instead observes what the accounts of a shared cluster did when a tool rejected valid requests. We measure behavior, not attitude: the logs show that accounts bypassed the tool within minutes, not why and not whether a person or an agent's retry did so, and with five accounts we cannot separate lost trust from missing features.

## References

Numbered in order of first citation. Web sources were accessed on 2026-10-07 unless an entry states otherwise.

[1] A. B. Yoo, M. A. Jette, and M. Grondona, "SLURM: Simple Linux utility for resource management," in *Job Scheduling Strategies for Parallel Processing (JSSPP 2003)*, Lecture Notes in Computer Science, vol. 2862. Berlin, Heidelberg: Springer, 2003, pp. 44-60, doi: 10.1007/10968987_3.

[2] Model Context Protocol, "Model Context Protocol specification, revision 2025-11-25." [Online]. Available: <https://modelcontextprotocol.io/specification/2025-11-25>

[3] J. Li, "Trusted credentials, untrusted behavior: Benchmarking LLM-agent security in high-performance computing," arXiv:2607.18485, Jul. 2026.

[4] P. Jadhav, H. Jin, E. Deelman, and P. Balaprakash, "Evaluating the efficacy of LLM-based reasoning for multiobjective HPC job scheduling," in *Proc. SC '25 Workshops Int. Conf. High Perform. Comput., Netw., Storage Anal.*, St. Louis, MO, USA, Nov. 2025, pp. 2234-2244, doi: 10.1145/3731599.3767584.

[5] N. Shahin and I. Alsmadi, "HPC-LLM: Practical domain adaptation and retrieval-augmented generation for HPC support," arXiv:2605.16347, May 2026.

[6] Z. Luo, Z. Shen, W. Yang, Z. Zhao, P. Jwalapuram, A. Saha, D. Sahoo, S. Savarese, C. Xiong, and J. Li, "MCP-Universe: Benchmarking large language models with real-world Model Context Protocol servers," arXiv:2508.14704, Aug. 2025.

[7] Y. Qin, S. Liang, Y. Ye, K. Zhu, L. Yan, Y. Lu, Y. Lin, X. Cong, X. Tang, B. Qian, S. Zhao, L. Hong, R. Tian, R. Xie, J. Zhou, M. Gerstein, D. Li, Z. Liu, and M. Sun, "ToolLLM: Facilitating large language models to master 16000+ real-world APIs," in *Proc. Int. Conf. Learn. Represent. (ICLR)*, 2024.

[8] X. Liu, H. Yu, H. Zhang, Y. Xu, X. Lei, H. Lai, Y. Gu, H. Ding, K. Men, K. Yang, S. Zhang, X. Deng, A. Zeng, Z. Du, C. Zhang, S. Shen, T. Zhang, Y. Su, H. Sun, M. Huang, Y. Dong, and J. Tang, "AgentBench: Evaluating LLMs as agents," in *Proc. Int. Conf. Learn. Represent. (ICLR)*, 2024.

[9] Y. Park, P. Park, and Z. Yang, "A census of public MCP servers for Slurm: Collection queries, code-scan tiers, per-repository verdicts and evidence," research artifact, 2026, released with this article, doi: 10.5281/zenodo.24919621. [Online]. Available: <https://github.com/SCH-EC-LAB/slurm-mcp-paper-release>

[10] M. Schwarzkopf, A. Konwinski, M. Abd-El-Malek, and J. Wilkes, "Omega: Flexible, scalable schedulers for large compute clusters," in *Proc. 8th ACM Eur. Conf. Comput. Syst. (EuroSys '13)*, Apr. 2013, pp. 351-364, doi: 10.1145/2465351.2465386.

[11] K. Ousterhout, P. Wendell, M. Zaharia, and I. Stoica, "Sparrow: Distributed, low latency scheduling," in *Proc. 24th ACM Symp. Oper. Syst. Princ. (SOSP '13)*, Nov. 2013, pp. 69-84, doi: 10.1145/2517349.2522716.

[12] M. Jeon, S. Venkataraman, A. Phanishayee, J. Qian, W. Xiao, and F. Yang, "Analysis of large-scale multi-tenant GPU clusters for DNN training workloads," in *Proc. 2019 USENIX Annu. Tech. Conf. (USENIX ATC '19)*, Renton, WA, USA, Jul. 2019, pp. 947-960.

[13] Q. Weng, W. Xiao, Y. Yu, W. Wang, C. Wang, J. He, Y. Li, L. Zhang, W. Lin, and Y. Ding, "MLaaS in the wild: Workload analysis and scheduling in large-scale heterogeneous GPU clusters," in *Proc. 19th USENIX Symp. Netw. Syst. Des. Implement. (NSDI '22)*, Renton, WA, USA, Apr. 2022, pp. 945-960.

[14] W. Jia, L. Xia, J. Wang, X. Zou, and K. Lei, "ReclaimNet: Reclaim-aware network protocols for voluntary GPU sharing," in *Proc. 2026 IEEE 34th Int. Conf. Netw. Protocols (ICNP)*, Tempe, AZ, USA, Oct. 2026, pp. 1-14, doi: 10.1109/icnp70509.2026.11783043. Preprint: arXiv:2605.28872, May 2026.

[15] P. Elvinger, F. Strati, N. Enright Jerger, and A. Klimovic, "Understanding GPU resource interference one level deeper," in *Proc. 2025 ACM Symp. Cloud Comput. (SoCC '25)*, Nov. 2025, pp. 687-694, doi: 10.1145/3772052.3772270.

[16] Y. Lei, J. Fernandez, V. Kypriotis, D. Skarlatos, E. Strubell, J. Sherry, and D. Vosler, "The energy cost of execution-idle in GPU clusters," arXiv:2604.04745, Apr. 2026.

[17] E. Sencan, D. Kulkarni, A. Coskun, and K. Konate, "Analyzing GPU utilization in HPC workloads: Insights from large-scale systems," in *Proc. Pract. Exp. Adv. Res. Comput. (PEARC '25)*, Columbus, OH, USA, Jul. 2025, pp. 1-8, doi: 10.1145/3708035.3736010.

[18] K. Kaczmarski, J. Narebski, and P. Przymus, "Underutilization in research GPU clusters: SE challenges," in *Proc. 23rd Int. Conf. Mining Softw. Repositories (MSR '26)*, Rio de Janeiro, Brazil, Apr. 2026, pp. 1042-1043, doi: 10.1145/3793302.3793559.

[19] W. Xiao, R. Bhardwaj, R. Ramjee, M. Sivathanu, N. Kwatra, Z. Han, P. Patel, X. Peng, H. Zhao, Q. Zhang, F. Yang, and L. Zhou, "Gandiva: Introspective cluster scheduling for deep learning," in *Proc. 13th USENIX Symp. Oper. Syst. Des. Implement. (OSDI '18)*, Carlsbad, CA, USA, Oct. 2018, pp. 595-610.

[20] J. Gu, M. Chowdhury, K. G. Shin, Y. Zhu, M. Jeon, J. Qian, H. Liu, and C. Guo, "Tiresias: A GPU cluster manager for distributed deep learning," in *Proc. 16th USENIX Symp. Netw. Syst. Des. Implement. (NSDI '19)*, Boston, MA, USA, Feb. 2019, pp. 485-500.

[21] Q. Hu, P. Sun, S. Yan, Y. Wen, and T. Zhang, "Characterization and prediction of deep learning workloads in large-scale GPU datacenters," in *Proc. Int. Conf. High Perform. Comput., Netw., Storage Anal. (SC '21)*, Nov. 2021, pp. 1-15, doi: 10.1145/3458817.3476223.

[22] B. Hindman, A. Konwinski, M. Zaharia, A. Ghodsi, A. D. Joseph, R. Katz, S. Shenker, and I. Stoica, "Mesos: A platform for fine-grained resource sharing in the data center," in *Proc. 8th USENIX Symp. Netw. Syst. Des. Implement. (NSDI '11)*, Boston, MA, USA, Mar. 2011.

[23] A. Verma, L. Pedrosa, M. Korupolu, D. Oppenheimer, E. Tune, and J. Wilkes, "Large-scale cluster management at Google with Borg," in *Proc. 10th Eur. Conf. Comput. Syst. (EuroSys '15)*, Apr. 2015, pp. 1-17, doi: 10.1145/2741948.2741964.

[24] B. Burns, B. Grant, D. Oppenheimer, E. Brewer, and J. Wilkes, "Borg, Omega, and Kubernetes," *Commun. ACM*, vol. 59, no. 5, pp. 50-57, May 2016, doi: 10.1145/2890784.

[25] The Kubernetes Authors, "pkg/scheduler/backend/cache/interface.go," kubernetes/kubernetes, GitHub repository, tag v1.37.3 (commit f81a9c5f9591), Nov. 2026. Accessed: Dec. 2, 2026. [Online]. Available: <https://github.com/kubernetes/kubernetes/blob/v1.37.3/pkg/scheduler/backend/cache/interface.go>

[26] Q. He, F. Zhang, G. Bian, W. Zhang, and Z. Li, "Resource deep matching for optimized task scheduling in heterogeneous distributed systems," *Cluster Comput.*, vol. 30, no. 1, Art. no. 35, Jan. 2027, doi: 10.1007/s10586-026-06828-w.

[27] V. Bregar and M. B. Juric, "Toward adaptive workload scheduling in Kubernetes across the edge-cloud continuum," *Cluster Comput.*, vol. 29, no. 15, Art. no. 850, Nov. 2026, doi: 10.1007/s10586-026-06669-7.

[28] M. Bishop and M. Dilger, "Checking for race conditions in file accesses," *Comput. Syst.*, vol. 9, no. 2, pp. 131-152, Spring 1996.

[29] S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, and Y. Cao, "ReAct: Synergizing reasoning and acting in language models," in *Proc. Int. Conf. Learn. Represent. (ICLR)*, 2023.

[30] X. Hou, Y. Zhao, S. Wang, and H. Wang, "Model Context Protocol (MCP): Landscape, security threats, and future research directions," *ACM Trans. Softw. Eng. Methodol.*, vol. 35, no. 10, pp. 1-37, 2026, doi: 10.1145/3796519.

[31] J. T. Halloran, B. Radosevich, and G. Black, "MCP safety audit: LLMs with the Model Context Protocol allow major security exploits," in *Assurance and Security for AI-enabled Systems 2026*, Proc. SPIE, vol. 14046, Art. 140460A, Jun. 2026, doi: 10.1117/12.3097390. Preprint: arXiv:2504.03767, Apr. 2025.

[32] K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, and M. Fritz, "Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection," in *Proc. 16th ACM Workshop Artif. Intell. Secur. (AISec '23)*, Nov. 2023, pp. 79-90, doi: 10.1145/3605764.3623985.

[33] J. Zhai, X. Zhou, H. Miao, Z. Li, Z. Li, and H. Yang, "PentestMCP: LLM and MCP based multi-agent framework for automated penetration testing," *Cluster Comput.*, vol. 29, no. 15, Art. no. 854, Nov. 2026, doi: 10.1007/s10586-026-06700-x.

[34] J. Liu and H. Li, "Trace-driven proactive autoscaling for cluster workloads via multi-horizon forecasting," *Cluster Comput.*, vol. 29, no. 14, Art. no. 787, Oct. 2026, doi: 10.1007/s10586-026-06609-5.

[35] M. Seyedkazemi Ardebili and A. Bartolini, "AOBench: A trace-driven, role-aware benchmark for agent operations in realistic environments," ver. 0.4.1, Zenodo, Aug. 2026, doi: 10.5281/zenodo.21854863.

[36] Globus Labs, "hpc-bridge: Extend AI coding agents into HPC via Globus Compute," GitHub repository, ver. 0.1.20, commit 743de8c41a6f, Oct. 6, 2026. Accessed: Oct. 7, 2026. [Online]. Available: <https://github.com/globus-labs/hpc-bridge>

[37] Determined AI, "Determined," GitHub repository, last commit c1e9c6d7b821, Mar. 20, 2025. Accessed: Oct. 7, 2026. [Online]. Available: <https://github.com/determined-ai/determined>

[38] Z. Yang, Z. Wu, M. Luo, W.-L. Chiang, R. Bhardwaj, W. Kwon, S. Zhuang, F. S. Luan, G. Mittal, S. Shenker, and I. Stoica, "SkyPilot: An intercloud broker for sky computing," in *Proc. 20th USENIX Symp. Netw. Syst. Des. Implement. (NSDI '23)*, Boston, MA, USA, Apr. 2023, pp. 437-455.

[39] dstack, "dstack," GitHub repository, commit c2850b2afc65, Oct. 7, 2026. Accessed: Oct. 7, 2026. [Online]. Available: <https://github.com/dstackai/dstack>

[40] D. Hudak, D. Johnson, A. Chalker, J. Nicklas, E. Franz, T. Dockendorf, and B. McMichael, "Open OnDemand: A web-based client portal for HPC centers," *J. Open Source Softw.*, vol. 3, no. 25, p. 622, May 2018, doi: 10.21105/joss.00622.

[41] B. J. Dietvorst, J. P. Simmons, and C. Massey, "Algorithm aversion: People erroneously avoid algorithms after seeing them err," *J. Exp. Psychol.: Gen.*, vol. 144, no. 1, pp. 114-126, Feb. 2015, doi: 10.1037/xge0000033.

[42] R. Parasuraman and V. Riley, "Humans and automation: Use, misuse, disuse, abuse," *Hum. Factors*, vol. 39, no. 2, pp. 230-253, Jun. 1997, doi: 10.1518/001872097778543886.

[43] NVIDIA, "NVIDIA Data Center GPU Manager (DCGM) documentation," ver. 4.6. Accessed: Oct. 7, 2026. [Online]. Available: <https://docs.nvidia.com/datacenter/dcgm/latest/index.html>

[44] C. J. Clopper and E. S. Pearson, "The use of confidence or fiducial limits illustrated in the case of the binomial," *Biometrika*, vol. 26, no. 4, pp. 404-413, 1934, doi: 10.1093/biomet/26.4.404.

[45] R. A. Fisher, "On the interpretation of χ² from contingency tables, and the calculation of P," *J. R. Stat. Soc.*, vol. 85, no. 1, pp. 87-94, Jan. 1922, doi: 10.2307/2340521.

[46] B. Efron, "Bootstrap methods: Another look at the jackknife," *Ann. Stat.*, vol. 7, no. 1, pp. 1-26, Jan. 1979, doi: 10.1214/aos/1176344552.

[47] SchedMD, "sbatch," Slurm Workload Manager documentation, ver. 26.11 (the cluster studied here ran Slurm 23.11.11). Accessed: Dec. 2, 2026. [Online]. Available: <https://slurm.schedmd.com/sbatch.html>

[48] R. A. Fisher, "The logic of inductive inference," *J. R. Stat. Soc.*, vol. 98, no. 1, pp. 39 ff., 1935, doi: 10.2307/2342435.
