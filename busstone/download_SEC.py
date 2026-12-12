# -*- coding: utf-8 -*-
"""
Created on Wed Oct 25 17:06:22 2023

@author: zhuhe
"""

from sec_edgar_downloader import Downloader
import glob
import os
import pandas
from datetime import timedelta

'''
For downloading 10 k files from SEC-EDGER
'''

def read_CIK(file):
    content = pandas.read_excel(file, sheet_name=-1)
    date_files = list(zip(
        content['Filed'] - timedelta(days=2),
        content['Filed'] + timedelta(days=2),
        content['CIK'],
        content['Reporting for']
        )
    )

    return date_files


def filing_folders(folder):
    # sec-edgar-downloader saves each filing to <folder>/sec-edgar-filings/<CIK>/10-K/<accession>
    return set(glob.glob(os.path.join(folder, 'sec-edgar-filings', '*', '10-K', '*')))


def add_date_to_name(path, date):
    '''
    Rename <accession> to <accession>_<period end date>: the scoring step
    reads the date from the folder name.
    '''
    if '_' in os.path.basename(path):
        return
    new_path = path + '_' + date
    if os.path.exists(new_path):
        print('not renaming {}: {} already exists'.format(path, new_path))
        return
    os.rename(path, new_path)


def download_files(date_files, folder, company, email, start_row=0):
    # the SEC asks automated downloads to identify themselves with a name and an email
    d1 = Downloader(company, email, folder)
    date_files = read_CIK(date_files)

    count = 0
    for start, end, CIK, date in date_files[start_row:]:
        start_date = str(start).split(' ')[0]
        end_date = str(end).split(' ')[0]
        CIK_num = CIK.split(' ')[1]
        before = filing_folders(folder)
        num_downloaded = d1.get(
            "10-K",
            CIK_num,
            after=start_date,
            before=end_date,
            download_details=True,
        )
        for path in filing_folders(folder) - before:
            add_date_to_name(path, str(date).split(' ')[0])
        count += num_downloaded
        print(CIK)
        print('number of files downloaded ', count)
