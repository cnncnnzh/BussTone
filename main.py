# -*- coding: utf-8 -*-
"""
Created on Tue Nov  7 17:23:48 2023

@author: zhuhe
"""

import argparse
from busstone.get_score import Score
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from busstone.download_SEC import download_files
import sys

parser = argparse.ArgumentParser(description='busstone')

parser.add_argument(
        "--mode",
        type=str,
        default="calculate",
        help="'download' for downloading SEC files; 'calculate' for calculating the tone scores"
)
parser.add_argument(
        "--date_files",
        type=str,
        help="download mode: Excel file listing the filings (columns 'Filed', 'CIK', 'Reporting for')"
)
parser.add_argument(
        "--folder",
        type=str,
        help="download mode: folder the SEC files are downloaded to"
)
parser.add_argument(
        "--company",
        type=str,
        help="download mode: your company or organization name, sent to the SEC as required for automated downloads"
)
parser.add_argument(
        "--email",
        type=str,
        help="download mode: your contact email, sent to the SEC as required for automated downloads"
)
parser.add_argument(
        "--start_row",
        default=0,
        type=int,
        help="download mode: row of the Excel file to start from, to resume an interrupted download"
)
parser.add_argument(
        "--root_dir",
        type=str,
        help="root directory of all SEC files"
)
parser.add_argument(
        "--result_dir",
        default="results",
        type=str,
        help="directory where results are saved"
)
parser.add_argument(
        "--write_script",
        default='true',
        type=str,
        help="determine if the extracted paragraphs are saved"
)
parser.add_argument(
        "--to_txt",
        default='true',
        type=str,
        help="ignored: the txt conversion is no longer used (kept so older commands still run)"
)
parser.add_argument(
        "--to_pdf",
        default='true',
        type=str,
        help="determine if the html is converted to pdf"
)
parser.add_argument(
        "--split",
        default='false',
        type=str,
        help="determine whether the paragraph is splitted into sentences"
)



args = parser.parse_args(sys.argv[1:])

if args.mode == "calculate":
    if not args.root_dir:
        parser.error("calculate mode needs --root_dir")
    tokenizer = AutoTokenizer.from_pretrained("ProsusAI/finbert")
    model = AutoModelForSequenceClassification.from_pretrained("ProsusAI/finbert")

    score = Score(
        args.root_dir,
        args.result_dir,
        args.to_pdf.lower(),
        args.write_script.lower(),
        args.split.lower()
    )
    score.gen_score(model, tokenizer)
    #score.write_score()

elif args.mode == "download":
    missing = [name for name in ('date_files', 'folder', 'company', 'email') if not getattr(args, name)]
    if missing:
        parser.error("download mode needs " + ", ".join('--' + name for name in missing))
    download_files(args.date_files, args.folder, args.company, args.email, args.start_row)

else:
    parser.error("--mode must be 'download' or 'calculate'")