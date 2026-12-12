# -*- coding: utf-8 -*-
"""
Created on Tue Nov  7 17:23:48 2023

@author: zhuhe
"""

import pandas as pd
import os
import torch
import traceback

from busstone.extract_script import gen_script
from busstone.extract_pdf import html_to_pdf, extract, semantic_filter

def need_check(all_texts):
    for text in all_texts:
        if len(text) > 30 and not (0 <= ord(text[0]) - ord('A') <= 25 or 0 <= ord(text[1]) - ord('A') <= 25):
            return True
    return False

class Score():

    def __init__(self, root,
                 result_root,
                 to_pdf,
                 write_script,
                 split):
        # Positive/Negative/Neutral are FinBERT's raw logits;
        # the *_prob columns are the same scores as probabilities (they sum to 1).
        self.columns = ['KID', 'Date', 'Label',
                        'Positive', 'Negative', 'Neutral',
                        'Positive_prob', 'Negative_prob', 'Neutral_prob',
                        'Truncated', 'Text', 'Character_count']
        self.root = root
        if not os.path.exists(result_root):
            os.mkdir(result_root)
        self.result_root = result_root
        self.to_pdf = to_pdf
        self.rows = []
        self.write_script = write_script
        self.split = split

    @property
    def table(self):
        return pd.DataFrame(self.rows, columns=self.columns)

    def gen_score(self, model, tokenizer):
        log_file = os.path.join(self.result_root, 'log.txt')
        for kid in sorted(os.listdir(self.root)):
            path1 = os.path.join(self.root, kid, '10-K')
            if not os.path.isdir(path1):
                self.log_failure(log_file, path1, 'no 10-K folder found\n')
                continue
            # one failing filing is logged and skipped; the company's other filings still run
            for kid_v in sorted(os.listdir(path1)):
                filing_dir = os.path.join(path1, kid_v)
                try:
                    self.rows += self.score_filing(kid, kid_v, filing_dir, model, tokenizer)
                except Exception:
                    self.log_failure(log_file, filing_dir, traceback.format_exc())
            self.write_score()

    def score_filing(self, kid, kid_v, filing_dir, model, tokenizer):
        print('analyzing {} ...'.format(kid_v))
        parts = kid_v.split('_')
        if len(parts) != 2:
            raise ValueError(
                "expected a folder named '<accession>_<period end date>', got '{}'".format(kid_v))
        prekid, date = parts

        dirc = os.path.join(filing_dir, 'primary-document.html')
        to_dirc = os.path.join(filing_dir, 'script.pdf')

        if self.to_pdf == 'true':
            html_to_pdf(dirc, to_dirc)
        elif os.path.exists(to_dirc):
            print('{} existed'.format(to_dirc))
        else:
            raise FileNotFoundError(
                '{} not found; run with --to_pdf true to create it'.format(to_dirc))

        #extract all the paragraphs
        paragraphs = extract(to_dirc)
        # the semantic filter is slow, so it only runs when its sentences are used
        all_scripts = semantic_filter(paragraphs) if self.split == 'true' else paragraphs

        if need_check(all_scripts) and self.split != 'true':
            to_file = os.path.join(self.result_root,  '_' + kid + '-' + date + '.txt')
        else:
            to_file = os.path.join(self.result_root, kid + '-' + date + '.txt')

        # generate tone scores
        label_index = {label.lower(): i for i, label in model.config.id2label.items()}
        max_length = model.config.max_position_embeddings
        rows = []
        for i, script in enumerate(all_scripts):
            if len(script) < 30:
                if self.write_script == 'true':
                    gen_script(script, to_file)
                continue
            # FinBERT reads at most 512 tokens: longer texts are cut to fit and flagged
            n_tokens = len(tokenizer(script)['input_ids'])
            inputs = tokenizer(script, return_tensors="pt", truncation=True, max_length=max_length)
            with torch.no_grad():
                logits = model(**inputs).logits[0]
            probs = torch.softmax(logits, dim=-1).tolist()
            logits = logits.tolist()
            rows.append({
                'KID': kid,
                'Date': date,
                'Label': i,
                'Positive': logits[label_index['positive']],
                'Negative': logits[label_index['negative']],
                'Neutral': logits[label_index['neutral']],
                'Positive_prob': probs[label_index['positive']],
                'Negative_prob': probs[label_index['negative']],
                'Neutral_prob': probs[label_index['neutral']],
                'Truncated': n_tokens > max_length,
                'Text': script,
                'Character_count': len(script),
            })
            if self.write_script == 'true':
                gen_script(script, to_file)
                gen_script(str(logits), to_file)
        return rows

    @staticmethod
    def log_failure(log_file, path, details):
        print('Analyzing {} not successful'.format(path))
        with open (log_file, 'a', encoding='utf-8') as f:
            f.write('Analyzing {} not successful\n'.format(path))
            f.write(details)
            f.write('------------------\n')

    def write_score(self):
        to_file = os.path.join(self.result_root, 'score.xlsx')
        print(f'save tabular results to {to_file}')
        self.table.to_excel(to_file)
