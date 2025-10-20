import pandas as pd
import warnings

warnings.filterwarnings('ignore', category=UserWarning, module='pandas')

def get_csv_texts_original(filename):
    df = pd.read_csv(filename, on_bad_lines='skip')
    print(f'Original function read {len(df)} rows.')

get_csv_texts_original('test_bug.csv')
