import os
import re
import pandas as pd
import numpy as np
from pathlib import Path

def process_txt_file(file_path):
    """
    解析SST txt文件中的全部时间步（支持多头信息）
    返回 DataFrame 列表（每个时间步一个180x360矩阵）
    """
    print(f"正在处理: {file_path}")

    dfs = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        i = 0
        header_re = re.compile(r"^\s*(\d+)\s+(\d+)\s+(\d{4})\s+(\d+)\s+rows\s+(\d+)\s+columns")
        total_len = len(lines)

        while i < total_len:
            m = header_re.match(lines[i])
            if not m:
                i += 1
                continue

            month = int(m.group(1))
            day = int(m.group(2))
            year = int(m.group(3))
            rows = int(m.group(4))
            cols = int(m.group(5))
            i += 1

            # 收集该时间步的数据，直到 rows*cols 填满
            data = []
            while i < total_len and len(data) < rows * cols:
                line_text = lines[i].strip()
                i += 1
                if not line_text:
                    continue
                # 用正则提取整数，处理粘连情况
                nums = re.findall(r"-?\d+", line_text)
                if nums:
                    data.extend(int(x) for x in nums)

            if len(data) < rows * cols:
                print(f"警告: {file_path} 时间步 {year}-{month}-{day} 数据不足 {len(data)}/{rows*cols}")
                continue

            data_array = np.array(data[:rows * cols], dtype=float).reshape(rows, cols)
            # 缺失值处理
            data_array[data_array == -1000] = np.nan
            data_array[data_array == -32768] = np.nan

            df = pd.DataFrame(data_array)
            df.insert(0, 'year', year)
            df.insert(1, 'month', month)
            df.insert(2, 'day', day)
            dfs.append(df)

        return dfs

    except Exception as e:
        print(f"处理文件 {file_path} 时出错: {str(e)}")
        return []

def process_all_files(raw_data_dir, output_dir):
    """
    处理raw_data目录下所有txt文件
    """
    # 创建输出目录
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # 遍历raw_data目录
    raw_data_path = Path(raw_data_dir)
    all_data = []
    
    # 查找所有txt文件
    txt_files = []
    for subdir in raw_data_path.iterdir():
        if subdir.is_dir():
            for file in subdir.glob('*.txt'):
                if file.is_file() and file.stat().st_size < 100 * 1024 * 1024:  # 小于100MB
                    txt_files.append(file)
    
    # 按文件名排序
    txt_files.sort()
    
    print(f"找到 {len(txt_files)} 个文件")
    
    # 处理每个文件
    for txt_file in txt_files:
        dfs = process_txt_file(txt_file)
        for df in dfs:
            all_data.append(df)
    
    if not all_data:
        print("没有成功处理任何文件!")
        return
    
    # 合并所有数据
    print("\n正在合并数据...")
    combined_df = pd.concat(all_data, ignore_index=True)
    
    # 按年月日排序
    combined_df = combined_df.sort_values(['year', 'month', 'day']).reset_index(drop=True)
    
    # 保存为CSV
    output_file = output_path / 'sst_data_combined.csv'
    print(f"\n正在保存到: {output_file}")
    combined_df.to_csv(output_file, index=False)
    
    print(f"\n处理完成!")
    print(f"合并数据形状: {combined_df.shape}")
    print(f"数据时间范围: {combined_df['year'].min()}-{combined_df['month'].min()}-{combined_df['day'].min()} 到 {combined_df['year'].max()}-{combined_df['month'].max()}-{combined_df['day'].max()}")
    print(f"输出文件: {output_file}")
    
    # 同时保存每年的数据到单独的CSV文件
    print("\n正在保存按年份分组的CSV文件...")
    for year in combined_df['year'].unique():
        year_df = combined_df[combined_df['year'] == year]
        year_file = output_path / f'sst_data_{year}.csv'
        year_df.to_csv(year_file, index=False)
        print(f"已保存: {year_file} (数据量: {len(year_df)}行)")
    
    # 显示数据统计信息
    print("\n数据统计:")
    print(f"总记录数: {len(combined_df)}")
    print(f"年份范围: {combined_df['year'].min()} - {combined_df['year'].max()}")
    print(f"缺失值比例: {combined_df.iloc[:, 3:].isna().sum().sum() / (combined_df.shape[0] * (combined_df.shape[1] - 3)) * 100:.2f}%")

if __name__ == "__main__":
    # 设置路径
    raw_data_dir = r"d:\Competition\test\2020A\raw_data"
    output_dir = r"d:\Competition\test\2020A\processed_data"
    
    print("=" * 60)
    print("SST数据处理程序")
    print("=" * 60)
    
    # 处理所有文件
    process_all_files(raw_data_dir, output_dir)
    
    print("\n" + "=" * 60)
    print("处理完成!")
    print("=" * 60)
