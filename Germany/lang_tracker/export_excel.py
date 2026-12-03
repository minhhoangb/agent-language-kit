"""Xuất bản xem Excel; không đọc ngược vào DB."""
from contextlib import closing
import os
import tempfile
from .db import connect
from .config import SKILLS
from .utils import inside

SHEETS={
    'grammar':['errors','exercises','error_items'],
    'writing':['writing_sessions','writing_issues','issue_events'],
    'vocabulary':['vocab_bank','vocab_reviews'],
    'reading':['reading_log'],'listening':['listening_log'],'speaking':['speaking_log'],
}


def export_all(root,config):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    exported=[]
    with closing(connect(root)) as con:
        for skill in SKILLS:
            for level in config['level_scale']:
                tables={}
                for table in SHEETS[skill]:
                    sql=f'SELECT * FROM {table} WHERE level=?'
                    if table=='exercises':
                        sql+=' AND module="grammar"'
                    cursor=con.execute(sql,(level,))
                    data=cursor.fetchall()
                    if data:
                        tables[table]=([c[0] for c in cursor.description],data)
                if not tables:
                    continue
                path=inside(root,skill.title(),level,'tracking.xlsx')
                path.parent.mkdir(parents=True,exist_ok=True)
                temp=inside(root,skill.title(),level,'.tracking.tmp.xlsx')
                old_tempdir=tempfile.tempdir
                local_temp=inside(root,'data','excel_tmp')
                local_temp.mkdir(parents=True,exist_ok=True)
                book=Workbook()
                book.remove(book.active)
                try:
                    # openpyxl cũng có file tạm nội bộ; buộc chúng nằm trong Germany.
                    tempfile.tempdir=str(local_temp)
                    for table,(headers,rows) in tables.items():
                        sheet=book.create_sheet(table[:31])
                        sheet.append(headers)
                        for row in rows:
                            sheet.append([ILLEGAL_CHARACTERS_RE.sub('',v) if isinstance(v,str) else v for v in row])
                            for cell in sheet[sheet.max_row]:
                                if isinstance(cell.value,str):
                                    cell.data_type='s'  # Nội dung người học không được thực thi như công thức.
                        sheet.freeze_panes='A2'
                        sheet.auto_filter.ref=sheet.dimensions
                        for cell in sheet[1]:
                            cell.font=Font(bold=True,color='FFFFFF')
                            cell.fill=PatternFill('solid',fgColor='245D47')
                        for column in sheet.columns:
                            sheet.column_dimensions[column[0].column_letter].width=min(55,max(12,max(len(str(c.value or '')) for c in column)+2))
                    book.save(temp)
                    os.replace(temp,path)
                    exported.append(path)
                except PermissionError:
                    print(f'Excel đang mở, đóng file rồi chạy python tracker.py export: {path}')
                except OSError as exc:
                    print(f'Không xuất được Excel {path.name}: {exc}. DB vẫn giữ dữ liệu; chạy export sau.')
                finally:
                    book.close()
                    tempfile.tempdir=old_tempdir
                    temp.unlink(missing_ok=True)
    return exported
