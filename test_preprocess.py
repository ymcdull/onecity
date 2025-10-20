import unittest
import pandas as pd
from Preprocess import get_csv_texts

class TestPreprocess(unittest.TestCase):

    def test_get_csv_texts(self):
        # Create a dummy CSV file with a bad line and Chinese characters
        with open('test.csv', 'w', encoding='utf-8') as f:
            f.write('第一列,第二列,第三列\\n')
            f.write('a,b,c,d\\n')
            f.write('数据一,数据二,数据三\\n')

        # Run the function
        texts = get_csv_texts('test.csv')

        # The function returns a list of texts, the first one is the original
        # The text is a string of concatenated headers and values
        self.assertNotIn('abcd', texts[0])
        self.assertIn('数据一数据二数据三', texts[0])
        self.assertIn('第一列第二列第三列', texts[0])

if __name__ == '__main__':
    unittest.main()
