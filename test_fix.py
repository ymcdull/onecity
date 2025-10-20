import pandas as pd
import warnings

warnings.filterwarnings('ignore', category=UserWarning, module='pandas')

def get_csv_texts_fixed(filename):
    df = pd.read_csv(filename, on_bad_lines='skip')
    print(f'Fixed function read {len(df)} rows.')

get_csv_texts_fixed('test_bug.csv')
