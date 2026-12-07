# Phase 2 result tables

Dev tuning run — 171 queries, queries sha256 `20f53ba084374466`.

### Dev: chunking x aggregation (k1=1.2, b=0.75)

| Method | R@1 | R@5 | R@10 | MRR | nDCG@5 | nDCG@10 |
|---|---:|---:|---:|---:|---:|---:|
| fixed_w256_o64 / max / k1=1.2 b=0.75 | 0.604 | 0.764 | 0.834 | 0.780 | 0.730 | 0.757 |
| fixed_w256_o64 / top3mean / k1=1.2 b=0.75 | 0.548 | 0.731 | 0.775 | 0.723 | 0.682 | 0.701 |
| fixed_w512_o64 / max / k1=1.2 b=0.75 | 0.644 | 0.801 | 0.845 | 0.816 | 0.774 | 0.792 |
| fixed_w512_o64 / top3mean / k1=1.2 b=0.75 | 0.587 | 0.760 | 0.810 | 0.747 | 0.714 | 0.735 |
| md_cap1024 / max / k1=1.2 b=0.75 | 0.629 | 0.795 | 0.843 | 0.791 | 0.760 | 0.781 |
| md_cap1024 / top3mean / k1=1.2 b=0.75 | 0.573 | 0.749 | 0.810 | 0.745 | 0.706 | 0.732 |
| md_cap512 / max / k1=1.2 b=0.75 | 0.618 | 0.805 | 0.870 | 0.806 | 0.776 | 0.800 |
| md_cap512 / top3mean / k1=1.2 b=0.75 | 0.556 | 0.767 | 0.798 | 0.734 | 0.708 | 0.720 |

### Test: BM25 / md_cap512 / max / k1=2.0 b=0.75 (164 queries)

| Method | R@1 | R@5 | R@10 | MRR | nDCG@5 | nDCG@10 |
|---|---:|---:|---:|---:|---:|---:|
| overall | 0.625 | 0.809 | 0.865 | 0.796 | 0.764 | 0.787 |
| documentation_qa | 0.817 | 0.930 | 0.930 | 0.861 | 0.875 | 0.875 |
| plugin_discovery | 0.478 | 0.716 | 0.817 | 0.747 | 0.680 | 0.721 |

### Test: subtype breakdown

| Method | R@1 | R@5 | R@10 | MRR | nDCG@5 | nDCG@10 |
|---|---:|---:|---:|---:|---:|---:|
| documentation_qa / capabilities | 0.667 | 0.889 | 0.889 | 0.741 | 0.778 | 0.778 |
| documentation_qa / commands | 0.667 | 0.778 | 0.778 | 0.724 | 0.722 | 0.722 |
| documentation_qa / configuration | 0.778 | 0.778 | 0.778 | 0.784 | 0.778 | 0.778 |
| documentation_qa / installation | 0.889 | 1.000 | 1.000 | 0.926 | 0.944 | 0.944 |
| documentation_qa / limitations | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| documentation_qa / options | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| documentation_qa / troubleshooting | 0.778 | 1.000 | 1.000 | 0.856 | 0.891 | 0.891 |
| documentation_qa / usage | 0.778 | 1.000 | 1.000 | 0.870 | 0.903 | 0.903 |
| plugin_discovery / constrained | 0.345 | 0.627 | 0.792 | 0.683 | 0.599 | 0.661 |
| plugin_discovery / lexical | 0.947 | 1.000 | 1.000 | 1.000 | 0.996 | 0.996 |
| plugin_discovery / semantic | 0.177 | 0.433 | 0.607 | 0.474 | 0.364 | 0.435 |
| plugin_discovery / technical_capability | 0.551 | 0.869 | 0.911 | 0.889 | 0.833 | 0.854 |

### Evidence-level diagnostic

| K | Evidence Hit@K |
|---|---:|
| 10 | 0.561 |
| 20 | 0.579 |

