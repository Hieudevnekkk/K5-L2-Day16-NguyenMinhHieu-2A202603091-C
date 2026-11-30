import os
import json
import io
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import cv2
import torch
import torchvision.models as models
import torchvision.transforms as T
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity
from ultralytics import YOLO
import matplotlib.pyplot as plt

BASE_DIR = r"C:\Users\DELL INSPIRON 5420\.gemini\antigravity\scratch\autocar_task_c"
IMG_DIR = os.path.join(BASE_DIR, "pool_images")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

BUDGET = 20
SEED = 42
np.random.seed(SEED)
torch.manual_seed(SEED)

print("1. Extracting unique images from test.parquet...")
df = pd.read_parquet(os.path.join(BASE_DIR, "test.parquet"))
unique_df = df.drop_duplicates(subset=["image_id"]).reset_index(drop=True)

with open(os.path.join(BASE_DIR, "objects.jsonl"), "r", encoding="utf-8") as f:
    obj_records = {rec["image_id"]: rec for rec in (json.loads(line) for line in f)}

records = []
for _, row in unique_df.iterrows():
    img_id = row["image_id"]
    img_path = os.path.join(IMG_DIR, f"{img_id}.jpg")
    if not os.path.exists(img_path):
        img_bytes = row["image"]["bytes"] if isinstance(row["image"], dict) else row["image"]
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        img.save(img_path, quality=92)
    records.append({"image_id": img_id, "path": img_path})

meta_df = pd.DataFrame(records)
print(f"Total unique images in pool: {len(meta_df)}")

print("2. Computing independent visual/ODD attributes & ground-truth hard cases...")
odd_groups = []
is_hard_list = []
hard_reasons_list = []
gt_classes_list = []
gt_groups_list = []

for idx, row in meta_df.iterrows():
    img_bgr = cv2.imread(row["path"])
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    overexposed_ratio = float(np.mean(gray > 235))

    rec = obj_records.get(row["image_id"], {})
    objs = rec.get("objects", [])
    n_objs = len(objs)

    min_area_ratio = 1.0
    classes = set()
    groups = set()
    for o in objs:
        classes.add(o.get("class_en", str(o.get("class_id", ""))))
        groups.add(o.get("group", "khác"))
        bbox = o.get("bbox", [])
        if len(bbox) == 4:
            # bbox could be [x1, y1, x2, y2] or [x, y, w, h]
            bw = abs(bbox[2] - bbox[0]) if bbox[2] > bbox[0] else bbox[2]
            bh = abs(bbox[3] - bbox[1]) if bbox[3] > bbox[1] else bbox[3]
            area_ratio = (bw * bh) / max(1, w * h)
            if area_ratio > 0:
                min_area_ratio = min(min_area_ratio, area_ratio)

    # Independent ODD Scene Category
    if brightness < 75:
        light_tag = "LowLight/Night"
    elif overexposed_ratio > 0.15:
        light_tag = "HighGlare"
    elif blur_var < 90:
        light_tag = "Blurry/Hazy"
    else:
        light_tag = "DaylightClear"

    density_tag = "Dense(>=3)" if n_objs >= 3 else ("Multi(2)" if n_objs == 2 else "Single(<=1)")
    odd_groups.append(f"{light_tag} | {density_tag}")

    # Independent Hard Case criteria
    reasons = []
    if brightness < 75:
        reasons.append("dark")
    if overexposed_ratio > 0.15:
        reasons.append("glare")
    if blur_var < 90:
        reasons.append("blur")
    if n_objs >= 3:
        reasons.append("dense_signs")
    if min_area_ratio < 0.004:
        reasons.append("tiny_target")

    is_hard_list.append(len(reasons) > 0)
    hard_reasons_list.append(",".join(reasons) if reasons else "normal")
    gt_classes_list.append(list(classes))
    gt_groups_list.append(list(groups))

meta_df["odd_group"] = odd_groups
meta_df["is_hard"] = is_hard_list
meta_df["hard_reasons"] = hard_reasons_list
meta_df["gt_classes"] = gt_classes_list
meta_df["gt_groups"] = gt_groups_list

print("Total ODD groups in pool:", meta_df["odd_group"].nunique())
print("Hard cases in pool:", int(meta_df["is_hard"].sum()), f"({meta_df['is_hard'].mean()*100:.1f}%)")

cache_path = os.path.join(BASE_DIR, "cache_features.npz")
if os.path.exists(cache_path):
    print("3-4. Loading cached embeddings & uncertainties...")
    cache = np.load(cache_path)
    embs_norm = cache["embs_norm"]
    uncertainties = cache["uncertainties"].tolist()
else:
    print("3. Extracting ResNet18 embeddings...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    resnet = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    resnet.fc = torch.nn.Identity()
    resnet = resnet.to(device).eval()

    transform = T.Compose([
        T.Resize((224, 224)),
        T.ToTensor(),
        T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    embs = []
    batch_imgs = []
    with torch.no_grad():
        for i, path in enumerate(meta_df["path"]):
            img = Image.open(path).convert("RGB")
            batch_imgs.append(transform(img))
            if len(batch_imgs) == 32 or i == len(meta_df) - 1:
                x = torch.stack(batch_imgs).to(device)
                feat = resnet(x).cpu().numpy()
                embs.append(feat)
                batch_imgs = []

    embs = np.vstack(embs)
    norms = np.linalg.norm(embs, axis=1, keepdims=True)
    embs_norm = embs / np.clip(norms, 1e-8, None)

    print("4. Running YOLOv8n for Uncertainty / Low-Confidence scoring...")
    yolo = YOLO("yolov8n.pt")
    uncertainties = []
    for i in range(0, len(meta_df), 32):
        batch_paths = meta_df["path"].iloc[i:i+32].tolist()
        results = yolo.predict(batch_paths, verbose=False, imgsz=320)
        for res in results:
            confs = res.boxes.conf.cpu().numpy() if res.boxes is not None and len(res.boxes) > 0 else np.array([])
            if len(confs) == 0:
                unc = 0.95
            else:
                unc = float(1.0 - np.mean(confs))
            uncertainties.append(unc)

    np.savez(cache_path, embs_norm=embs_norm, uncertainties=np.array(uncertainties))

meta_df["uncertainty"] = uncertainties

print("5. Selecting 20 images with 3 strategies...")
# Strategy A: Random
idx_random = np.random.choice(len(meta_df), size=BUDGET, replace=False)

# Strategy B: Low-Confidence Only
idx_lowconf = np.argsort(-meta_df["uncertainty"].values)[:BUDGET]

# Strategy C: Iterative Loop (Top 25% Uncertain -> Embedding Deduplicate Immediately -> Repeat)
SIM_DEDUP_THRESH = 0.84
remaining = np.arange(len(meta_df))
selected_hybrid = []
loop_logs = []

round_idx = 0
while len(selected_hybrid) < BUDGET and len(remaining) > 0:
    round_idx += 1
    # 1. Take Top 25% most uncertain from current remaining pool
    rem_unc = meta_df["uncertainty"].values[remaining]
    top_k = max(1, int(np.ceil(len(remaining) * 0.25)))
    top_local = np.argsort(-rem_unc)[:top_k]
    cand_global = remaining[top_local]

    # 2. Pick the highest-uncertainty sample from the current Top 25% batch
    best_idx = int(cand_global[0])
    selected_hybrid.append(best_idx)

    # 3. Embedding deduplication: remove best_idx AND all near-duplicates (sim >= SIM_DEDUP_THRESH) from remaining
    sims = cosine_similarity(embs_norm[remaining], embs_norm[[best_idx]]).ravel()
    keep_mask = (remaining != best_idx) & (sims < SIM_DEDUP_THRESH)
    purged_cnt = int(np.sum(~keep_mask)) - 1
    loop_logs.append({
        "round": round_idx,
        "pool_before": int(len(remaining)),
        "selected_id": meta_df.iloc[best_idx]["image_id"],
        "uncertainty": round(float(meta_df.iloc[best_idx]["uncertainty"]), 3),
        "purged_dups": max(0, purged_cnt),
        "pool_after": int(np.sum(keep_mask)),
    })
    remaining = remaining[keep_mask]

# Safety fallback if pool exhausted early
if len(selected_hybrid) < BUDGET:
    unselected = np.array([i for i in range(len(meta_df)) if i not in selected_hybrid])
    while len(selected_hybrid) < BUDGET and len(unselected) > 0:
        sims = cosine_similarity(embs_norm[unselected], embs_norm[selected_hybrid])
        min_dists = 1.0 - np.max(sims, axis=1)
        pick = int(unselected[np.argmax(min_dists)])
        selected_hybrid.append(pick)
        unselected = unselected[unselected != pick]

idx_hybrid = np.array(selected_hybrid)
print(f"Loop completed in {round_idx} rounds. Total purged duplicates: {sum(x['purged_dups'] for x in loop_logs)}")
pd.DataFrame(loop_logs).to_csv(os.path.join(OUT_DIR, "loop_trace.csv"), index=False, encoding="utf-8-sig")

def evaluate_selection(name, indices):
    sub = meta_df.iloc[indices]
    odd_cov = sub["odd_group"].nunique()
    all_classes = set(c for cl in sub["gt_classes"] for c in cl)
    hard_rate = float(sub["is_hard"].mean() * 100)
    hard_cnt = int(sub["is_hard"].sum())

    # Near-duplicate pairs (cosine similarity > 0.88)
    sim_mat = cosine_similarity(embs_norm[indices])
    near_dups = 0
    for i in range(len(indices)):
        for j in range(i + 1, len(indices)):
            if sim_mat[i, j] > 0.88:
                near_dups += 1

    return {
        "Method": name,
        "Selected": len(indices),
        "ODD_Groups_Covered": int(odd_cov),
        "Total_ODD_Groups": int(meta_df["odd_group"].nunique()),
        "Unique_Sign_Classes": len(all_classes),
        "Near_Duplicate_Pairs": int(near_dups),
        "Verified_Hard_Count": hard_cnt,
        "Verified_Hard_Rate_Pct": round(hard_rate, 1),
    }

summary = [
    evaluate_selection("Random", idx_random),
    evaluate_selection("Low-Confidence", idx_lowconf),
    evaluate_selection("Loop (Top25%+Dedup)", idx_hybrid),
]
sum_df = pd.DataFrame(summary)
print("\n=== EVALUATION SUMMARY ===")
print(sum_df.to_string(index=False))
sum_df.to_csv(os.path.join(OUT_DIR, "results_summary.csv"), index=False, encoding="utf-8-sig")

# Save selected image lists
selections = {"random": idx_random, "lowconf": idx_lowconf, "hybrid": idx_hybrid}
for key, idxs in selections.items():
    meta_df.iloc[idxs][["image_id", "odd_group", "is_hard", "hard_reasons", "uncertainty"]].to_csv(
        os.path.join(OUT_DIR, f"selected_{key}.csv"), index=False, encoding="utf-8-sig"
    )

print("6. Generating 4x5 visual grids and comparison chart...")
def make_grid(indices, title, out_path):
    fig, axes = plt.subplots(4, 5, figsize=(15, 11))
    fig.suptitle(title, fontsize=16, fontweight="bold", y=0.98)
    for ax, idx in zip(axes.flat, indices):
        row = meta_df.iloc[idx]
        img = Image.open(row["path"]).convert("RGB")
        ax.imshow(img)
        badge = "HARD" if row["is_hard"] else "NORM"
        color = "#d62728" if row["is_hard"] else "#2ca02c"
        ax.set_title(f"{row['image_id']} [{badge}]\n{row['odd_group'].split(' | ')[0]}", fontsize=8.5, color=color, fontweight="bold")
        ax.axis("off")
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(out_path, dpi=150)
    plt.close(fig)

make_grid(idx_random, "1. Random Sampling (20/622 images)", os.path.join(OUT_DIR, "grid_random.png"))
make_grid(idx_lowconf, "2. Low-Confidence Only (20/622 images)", os.path.join(OUT_DIR, "grid_lowconf.png"))
make_grid(idx_hybrid, "3. Iterative Loop: Top 25% Hard + Embedding Dedup (20/622 images)", os.path.join(OUT_DIR, "grid_hybrid.png"))

# Comparison chart
fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
methods = sum_df["Method"].tolist()
colors = ["#7f7f7f", "#ff7f0e", "#1f77b4"]

axes[0].bar(methods, sum_df["ODD_Groups_Covered"], color=colors)
axes[0].set_title("ODD Scene Groups Covered\n(Higher is better)")
axes[0].set_ylim(0, max(sum_df["ODD_Groups_Covered"]) + 3)
for i, v in enumerate(sum_df["ODD_Groups_Covered"]):
    axes[0].text(i, v + 0.3, str(v), ha="center", fontweight="bold")

axes[1].bar(methods, sum_df["Near_Duplicate_Pairs"], color=colors)
axes[1].set_title("Near-Duplicate Pairs (sim > 0.88)\n(Lower is better)")
axes[1].set_ylim(0, max(sum_df["Near_Duplicate_Pairs"]) + 5)
for i, v in enumerate(sum_df["Near_Duplicate_Pairs"]):
    axes[1].text(i, v + 0.3, str(v), ha="center", fontweight="bold")

axes[2].bar(methods, sum_df["Verified_Hard_Rate_Pct"], color=colors)
axes[2].set_title("Verified Hard Case Rate (%)\n(Higher is better)")
axes[2].set_ylim(0, 105)
for i, v in enumerate(sum_df["Verified_Hard_Rate_Pct"]):
    axes[2].text(i, v + 2, f"{v}%", ha="center", fontweight="bold")

for ax in axes:
    ax.tick_params(axis="x", rotation=12)

plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "comparison_chart.png"), dpi=150)
plt.close(fig)

print("ALL DONE! Outputs saved to:", OUT_DIR)
