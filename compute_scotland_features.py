import os
from pathlib import Path
import numpy as np
import pandas as pd

PROCESSED_DIR = Path(r"d:\Competition\test\2020A\processed_data")
INPUT_FILE = PROCESSED_DIR / "sst_data_combined.csv"
OUTPUT_FILE = PROCESSED_DIR / "scotland_fishery_ready.csv"

# 映射：行索引 i -> 纬度 = 89.5 - i；列索引 j -> 经度(东经) = j + 0.5

def build_time_groups(df: pd.DataFrame):
    # 假设每个 (year, month, day) 组有180行（纬度带）
    df = df.copy()
    df["time_key"] = list(zip(df["year"], df["month"], df["day"]))
    # 在每个时间组内添加行索引（0..179）
    df["row_idx"] = df.groupby("time_key").cumcount()
    return df


def df_to_cube(df: pd.DataFrame):
    # 提取时间步
    time_keys = df["time_key"].unique().tolist()
    T = len(time_keys)
    lat_count = 180
    lon_cols = [c for c in df.columns if c not in ["year", "month", "day", "time_key", "row_idx"]]
    lon_cols_sorted = sorted(map(int, lon_cols))  # 0..359
    L = lat_count
    M = len(lon_cols_sorted)

    # 初始化立方体 [T, L, M]
    cube = np.full((T, L, M), np.nan, dtype=float)

    # 填充数据（原始单位需除以100转摄氏度）
    for t_idx, tk in enumerate(time_keys):
        sub = df[df["time_key"] == tk].sort_values("row_idx")
        # 安全检查：确保有180行
        if len(sub) != L:
            # 若不足，尝试截断/填充
            sub = sub.head(L)
        mat = sub[[str(i) for i in lon_cols_sorted]].to_numpy(dtype=float)
        # 单位转换
        mat = mat / 100.0
        cube[t_idx, :, :] = mat
    return cube, time_keys, lon_cols_sorted


def get_latitudes():
    # 0..179 -> 89.5 .. -89.5
    return np.array([89.5 - i for i in range(180)], dtype=float)


def get_longitudes(lon_idx):
    # 列 j -> 经度(东经) = j + 0.5
    return np.array([j + 0.5 for j in lon_idx], dtype=float)


def region_indices(latitudes, longitudes):
    # 目标区域：纬度 50N-75N；经度 340E-10E（跨越经度0，需要环绕）
    lat_mask = (latitudes >= 50.0) & (latitudes <= 75.0)
    lon_mask = (longitudes >= 340.0) | (longitudes <= 10.0)
    lat_idx = np.where(lat_mask)[0]
    lon_idx = np.where(lon_mask)[0]
    return lat_idx, lon_idx


def nearshore_indices(latitudes, longitudes):
    # 苏格兰近海：纬度 55N-62N；经度同区域筛选
    lat_mask = (latitudes >= 55.0) & (latitudes <= 62.0)
    lon_mask = (longitudes >= 340.0) | (longitudes <= 10.0)
    return np.where(lat_mask)[0], np.where(lon_mask)[0]


def handle_outliers(cube, orig_land_mask=None):
    # 物理阈值 [-2, 35] 摄氏度；将异常值设为NaN，并仅对异常产生的NaN进行时间插值
    T, L, M = cube.shape
    outlier_mask = (cube < -2.0) | (cube > 35.0)
    # 保存原始NaN（陆地掩码），用于避免填充
    if orig_land_mask is None:
        orig_land_mask = np.isnan(cube)
    # 将异常值置NaN
    cube_clean = cube.copy()
    cube_clean[outlier_mask] = np.nan

    # 针对每个网格点沿时间轴插值，仅填充由异常引入的NaN
    for i in range(L):
        for j in range(M):
            series = cube_clean[:, i, j]
            # 仅对 outlier NaN 尝试插值，保持土地 NaN
            fill_mask = outlier_mask[:, i, j]
            if not np.any(fill_mask):
                continue
            # 构造可插值的时间序列（保留土地NaN）
            s = pd.Series(series)
            # 邻近时间点均值插值：用linear更合理；不足时保留NaN
            s_interp = s.interpolate(method="linear", limit_direction="both")
            # 仅回写需要填充的位置
            series[fill_mask] = s_interp.values[fill_mask]
            cube_clean[:, i, j] = series
    return cube_clean


def isotherm_mean_lat(cube, latitudes, lat_idx, lon_idx, threshold):
    # 计算每个时间步的等温线纬度（跨经度平均），返回长度为T的向量
    T = cube.shape[0]
    res = np.full(T, np.nan, dtype=float)
    # 为保证南到北顺序，提取该区域的纬度与数据
    lat_sub = latitudes[lat_idx]
    # 从南到北排序（50->75）
    order = np.argsort(lat_sub)
    lat_sorted = lat_sub[order]

    for t in range(T):
        mat = cube[t, lat_idx[:, None], lon_idx]  # 形状 (len(lat_idx), len(lon_idx))
        mat = mat[order, :]  # 纬度按升序
        crossings = []
        # 对每个经度列，寻找阈值的南北向零穿越
        for k in range(mat.shape[1]):
            col = mat[:, k]
            diff = col - threshold
            # 找符号变化的区段
            sign = np.sign(diff)
            changes = np.where(np.diff(sign) != 0)[0]
            if changes.size == 0:
                continue
            # 取最靠南的第一个穿越
            idx0 = changes[0]
            v1, v2 = diff[idx0], diff[idx0 + 1]
            lat1, lat2 = lat_sorted[idx0], lat_sorted[idx0 + 1]
            if (v2 - v1) == 0:
                crossings.append(lat1)
            else:
                # 线性插值：lat = lat1 + (thr - col1) / (col2 - col1) * (lat2 - lat1)
                col1 = col[idx0]
                col2 = col[idx0 + 1]
                thr = threshold
                lat_cross = lat1 + (thr - col1) / (col2 - col1) * (lat2 - lat1)
                crossings.append(lat_cross)
        if len(crossings) > 0:
            res[t] = float(np.nanmean(crossings))
        else:
            res[t] = np.nan
    return res


def regional_month_mean(cube, lat_idx, lon_idx):
    # 对每个时间步，计算区域内（苏格兰近海）均值（忽略NaN）
    T = cube.shape[0]
    res = np.full(T, np.nan, dtype=float)
    for t in range(T):
        sub = cube[t, lat_idx[:, None], lon_idx]
        res[t] = float(np.nanmean(sub))
    return res


def main():
    print("加载CSV并构建数据立方...")
    df = pd.read_csv(INPUT_FILE)
    df = build_time_groups(df)

    cube, time_keys, lon_idx = df_to_cube(df)
    latitudes = get_latitudes()
    longitudes = get_longitudes(lon_idx)

    print("区域索引与异常值处理...")
    region_lat_idx, region_lon_idx = region_indices(latitudes, longitudes)
    near_lat_idx, near_lon_idx = nearshore_indices(latitudes, longitudes)

    # 保存原始陆地掩码并做异常插值
    orig_land_mask = np.isnan(cube)
    cube_clean = handle_outliers(cube, orig_land_mask)

    print("计算等温线与区域均值...")
    iso6 = isotherm_mean_lat(cube_clean, latitudes, region_lat_idx, region_lon_idx, threshold=6.0)
    iso12 = isotherm_mean_lat(cube_clean, latitudes, region_lat_idx, region_lon_idx, threshold=12.0)
    avg_near = regional_month_mean(cube_clean, near_lat_idx, region_lon_idx)

    # 组织输出
    out = pd.DataFrame({
        "Year": [tk[0] for tk in time_keys],
        "Month": [tk[1] for tk in time_keys],
        "Avg_SST": avg_near,
        "Isotherm_6C_Lat": iso6,
        "Isotherm_12C_Lat": iso12,
    })

    # 保存
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUTPUT_FILE, index=False)
    print(f"已生成: {OUTPUT_FILE}")
    print(out.head())

if __name__ == "__main__":
    main()
