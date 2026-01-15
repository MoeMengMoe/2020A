import os
import pandas as pd
import numpy as np
from pathlib import Path

def process_txt_file(file_path):
    """
    处理单个SST txt文件
    返回处理后的DataFrame
    """
    print(f"正在处理: {file_path}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # 解析第一行头信息
        header = lines[0].strip().split()
        month = int(header[0])
        day = int(header[1])
        year = int(header[2])
        rows = int(header[3])  # 180
        cols = int(header[5])  # 360
        
        # 读取数据矩阵 - 使用更灵活的解析方法
        data = []
        for line in lines[1:]:
            line_text = line.strip()
            if not line_text:  # 跳过空行
                continue
                
            # 按固定宽度或空格分割数字
            # 尝试处理没有空格分隔的数字（通常是-32768或-1000这样的固定宽度数字）
            values = []
            parts = line_text.split()
            
            for part in parts:
                # 如果一个部分包含多个数字粘在一起
                if len(part) > 6:  # 可能是多个数字连接
                    # 尝试按6个字符分割（-32768是6个字符，-1000是5个字符，-180是4个字符）
                    i = 0
                    while i < len(part):
                        # 尝试不同长度
                        found = False
                        for length in [6, 5, 4, 3]:
                            if i + length <= len(part):
                                try:
                                    num = int(part[i:i+length])
                                    values.append(num)
                                    i += length
                                    found = True
                                    break
                                except ValueError:
                                    continue
                        if not found:
                            i += 1
                else:
                    try:
                        values.append(int(part))
                    except ValueError:
                        continue
            
            data.extend(values)
        
        # 将数据转换为numpy数组并reshape
        if len(data) < rows * cols:
            print(f"警告: 数据量不足 ({len(data)} < {rows * cols}), 文件: {file_path}")
            return None
            
        data_array = np.array(data[:rows * cols]).reshape(rows, cols)
        
        # 替换缺失值为NaN
        data_array = data_array.astype(float)
        data_array[data_array == -1000] = np.nan
        data_array[data_array == -32768] = np.nan
        
        # 创建DataFrame
        df = pd.DataFrame(data_array)
        
        # 添加元数据列
        df.insert(0, 'year', year)
        df.insert(1, 'month', month)
        df.insert(2, 'day', day)
        
        return df
        
    except Exception as e:
        print(f"处理文件 {file_path} 时出错: {str(e)}")
        return None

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
        df = process_txt_file(txt_file)
        if df is not None:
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
