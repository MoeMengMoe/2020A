<<<<<<< HEAD
# 2020A
=======
# SST数据处理说明

## 数据处理结果

已成功将raw_data文件夹下的所有txt文档转换为CSV格式，便于后续处理和分析。

### 输出文件

所有处理后的文件保存在 `processed_data` 文件夹中:

1. **sst_data_combined.csv** - 合并所有年份的完整数据集
   - 共1620行记录
   - 363列 (3列元数据 + 360列经度数据)
   
2. **按年份分组的文件**:
   - sst_data_1991.csv
   - sst_data_2008.csv
   - sst_data_2009.csv
   - sst_data_2010.csv
   - sst_data_2011.csv
   - sst_data_2012.csv
   - sst_data_2013.csv
   - sst_data_2014.csv
   - sst_data_2015.csv

### 数据格式

CSV文件结构:
- **year**: 年份
- **month**: 月份
- **day**: 日期
- **0-359**: 360列经度数据 (代表0-360度经度)
- 每行代表特定时间点的一个纬度带的海洋表面温度数据

### 数据说明

- 原始数据为180行×360列的全球SST温度矩阵
- 缺失值(原始数据中的-1000和-32768)已转换为NaN
- 缺失值比例: 36.51%
- 数据时间范围: 1991-2015年
- 温度单位: 原始单位的1/100 (需要除以100得到实际温度)

### 使用示例

```python
import pandas as pd

# 读取合并数据
df = pd.read_csv('processed_data/sst_data_combined.csv')

# 读取特定年份数据
df_2015 = pd.read_csv('processed_data/sst_data_2015.csv')

# 查看数据
print(df.head())
print(f"数据形状: {df.shape}")
```

### 处理脚本

使用 `process_sst_data.py` 可以重新处理数据:

```bash
python process_sst_data.py
```

该脚本会:
1. 扫描raw_data文件夹下所有txt文件
2. 解析SST数据格式
3. 转换缺失值
4. 生成合并的CSV和按年份分组的CSV文件
>>>>>>> cfb8c4a (HADISST data)
