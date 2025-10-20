#!/usr/bin/env python
# coding: utf-8

# In[1]:


## This notebook is to pre-process data,and store as new input data for model


# In[20]:


from glob import glob
import os
import pandas as pd
from collections import defaultdict
import numpy as np
import re

import xlrd

from xlrd import XLRDError
from xlrd.compdoc import CompDocError
from pandas.errors import ParserError

from tqdm import tqdm_notebook
import pickle


# In[135]:


KEEP_LEN = 300 # 预处理数据是每个文件保留的最长字符数
RANDOM_SAMPLE_NUM = 5 # 对于给个输入文件，做随机数据增强的次数
PUNCT_SET = set("#《》【】[]") # 保留这些预定义的标点


# In[22]:


with open('tmp_input/pinyin_map_1206.pkl', 'rb') as f:
    pinyin_chinese_map, add_tokens = pickle.load(f)

if __name__ == '__main__':
    answer_df = pd.read_csv("../input/answer_train.csv")
    test_df = pd.read_csv("../input/submit_example_test1.csv")
    test2_df = pd.read_csv("../input/submit_example_test2.csv")


# In[24]:


    len(pinyin_chinese_map), len(add_tokens)


    # In[29]:


    import random


    # In[42]:


    pinyin_chinese_map.pop('xb')


    # In[44]:


    pinyin_chinese_map.pop('mfmc')


# In[62]:


def _find_substr_match(col, substr_len):
    """发现有些很长的纯拼音字符串，尝试substring匹配，来找到对应中文"""
    for i in range(len(col)-substr_len + 1):
        if col[i:i+substr_len] in pinyin_chinese_map and (i %2 != 1 or i+substr_len == len(col)):
            return pinyin_chinese_map[col[i:i+substr_len]]
    return None


# In[80]:


def find_substr_match(col):
    """发现有些很长的纯拼音字符串，尝试substring匹配，来找到对应中文"""
    mapped_chinese = None
    if re.sub(r'[a-z0-9]', '', col.lower()) == "" and len(col) > 4 and col not in pinyin_chinese_map:
        for substr_len in range(10, 3, -1):
            mapped_chinese = _find_substr_match(col, substr_len)
            if mapped_chinese:
                return mapped_chinese
    return None


# In[82]:


def is_chinese(uchar: str) -> bool:
    # 暂时保留以下字符，看看CV是否提高
    if uchar in PUNCT_SET:
        return True
    if uchar >= '\u4e00' and uchar <= '\u9fa5':
        return True
    else:
        return False

def reserve_chinese(content: str, threshold: int = 512) -> str:
    content_str = ''
    c = 0
    for i in content:
        if c == threshold:
            break
        if is_chinese(i):
            content_str += i
            c += 1
    return content_str

def filter_cols(cols):
    res = []
    for col in cols:
        if col == 'index' or 'Unnamed' in col:
            continue
        # For following cases, check if they exists in `pinyin_chinese_map`
        # if so, replace them with chinese characters
        # if not, ignore them
        col_lower = col.lower()
        if re.sub(r'[a-z0-9_]', '', col_lower) == "":
            if col_lower in pinyin_chinese_map:
                # 匹配中文
                res.append(pinyin_chinese_map[col_lower])
                continue
            matched_chinese = find_substr_match(col_lower)
            if matched_chinese:
                res.append(matched_chinese)
            elif col_lower in add_tokens:
                res.append(col_lower)
        # Keep long header, like HTML cases, 只保留其中的中文
        else:
            res.append(reserve_chinese(col, -1))
    return res

def get_content_from_cell_values(cell_values):
    """cell_values is a 1d numpy array"""
    content = "".join(cell_values)
    content = reserve_chinese(content, KEEP_LEN)
    return content

def process_header_and_content(cols, cell_values, how='first'):
    """Data Augmentation based on different methods."""
    cols = filter_cols(cols)
    # Based on different method, prepare header and content string
    if how == 'first':
        cell_values = cell_values.ravel()
    elif how == 'reverse_rows':
        cell_values = cell_values[::-1].ravel()
    elif how == 'random_rows':
        np.random.shuffle(cell_values)
        cell_values = cell_values.ravel()
    elif how == 'random':
        np.random.shuffle(cols)
        cell_values = cell_values.ravel()
        np.random.shuffle(cell_values)
    header = "".join(cols)
    cell_values = cell_values.astype(str)
    content = get_content_from_cell_values(cell_values)
    return header, content

def get_text_use_xlrd(xl_workbook, how='first'):
    """`how` can be 'first', 'last' and 'random'"""
    text = ""
    for sheet_name in xl_workbook.sheet_names():
        xl_sheet = xl_workbook.sheet_by_name(sheet_name)
        if xl_sheet.nrows > 0:
            # Get header & content cell_values
            cols = np.array(xl_sheet._cell_values[0]).astype(str)
            cell_values = np.array(xl_sheet._cell_values[1:])
            header, content = process_header_and_content(cols, cell_values, how)
            text += reserve_chinese(sheet_name) + header + content
            if len(text) >= KEEP_LEN:
                text = text[:KEEP_LEN]
                break
    return text


def get_text_from_dataframe(df, how='first'):
    """`how` can be 'first', 'last' and 'random'"""
    # Get header & content cell_values
    cols = list(df)
    cell_values = df.values
    header, content = process_header_and_content(cols, cell_values, how)
    text = header + content
    text = text[:KEEP_LEN]
    return text

def get_xls_texts(filename):
    xl_workbook = xlrd.open_workbook(filename, on_demand = True)
    texts = []
    texts.append(get_text_use_xlrd(xl_workbook, how='first'))
    texts.append(get_text_use_xlrd(xl_workbook, how='reverse_rows'))
    texts.append(get_text_use_xlrd(xl_workbook, how='random_rows'))
    for _ in range(RANDOM_SAMPLE_NUM):
        texts.append(get_text_use_xlrd(xl_workbook, how='random'))
    xl_workbook.release_resources()
    return texts

def get_csv_texts(filename):
    if filename in {'../input/train/社区服务中心.csv', '../input/test2/3a005470f08021e03ccd9317d23021b9.csv'}:
        df = pd.read_csv(filename, nrows=100, usecols = range(4), on_bad_lines='skip').reset_index().fillna("")
    else:
        df = pd.read_csv(filename, nrows=100, on_bad_lines='skip').reset_index().fillna("")
    texts = []
    texts.append(get_text_from_dataframe(df, how='first'))
    texts.append(get_text_from_dataframe(df, how='reverse_rows'))
    texts.append(get_text_from_dataframe(df, how='random_rows'))
    for _ in range(RANDOM_SAMPLE_NUM):
        texts.append(get_text_from_dataframe(df, how='random'))
    return texts


# In[78]:


def preprocess(df):
    """数据预处理,读取所有xls和csv文件,返回dictionary: {filename: list of texts}"""
    texts_augment = {}
    for _, row in tqdm_notebook(df.iterrows(), total=df.shape[0]):
    # for _, row in tqdm_notebook(df.head(2000).tail(10).iterrows(), total=10):
        filename = rf"../input/{row['filename']}"
        if filename[-3:] == 'xls':
            try:
                texts = get_xls_texts(filename)
            except:
                try:
                    texts = get_csv_texts(filename)
                except (pd.io.common.EmptyDataError, XLRDError, UnicodeDecodeError, pd.errors.ParserError, CompDocError):
                    print(filename)
                    texts = ["ERROR"] * (3 + RANDOM_SAMPLE_NUM)
        elif filename[-3:] == 'csv':
            try:
                texts = get_csv_texts(filename)
            except (pd.io.common.EmptyDataError, XLRDError, UnicodeDecodeError, pd.errors.ParserError, CompDocError):
                print(filename)
                texts = ["ERROR"] * (3 + RANDOM_SAMPLE_NUM)
        texts_augment[row['filename']] = texts
    return texts_augment


# In[85]:


    get_ipython().run_cell_magic('time', '', 'train_texts_augment = preprocess(answer_df)\\n')


    # In[86]:


    answer_df['text'] = answer_df.filename.map(train_texts_augment)


    # In[87]:


    answer_df.to_csv("../tmp_input/train_df_processed_1207_aug_5_chinese.csv", index=False)


    # In[133]:


    df1206 = pd.read_csv("../output/content_only_prediction_1206.csv")


    # In[136]:


    get_ipython().run_cell_magic('time', '', 'test_texts_augment = preprocess(df1206)\\n')


    # In[137]:


    test2_df['text'] = test2_df.filename.map(test_texts_augment)
    test2_df.to_csv("../tmp_input/test_df_processed_1207_chinese.csv", index=False)
