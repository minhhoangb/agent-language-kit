"""Excel chỉ là bản xem; xuất riêng từng kỹ năng/mức, không đọc ngược."""
import os
import tempfile
from .utils import SKILLS, safe_path

TABLES={
    'grammar':('errors','exercises'),
    'writing':('writing_sessions','writing_issue_events'),
    'vocabulary':('vocab_bank','vocab_reviews','vocab_updates'),
    'reading':('reading_log',),'listening':('listening_log',),'speaking':('speaking_log',),
}

def safe_cell(value):
    if isinstance(value,str):
        from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
        value=ILLEGAL_CHARACTERS_RE.sub('',value)
    # Nội dung bài học là văn bản, không cho Excel hiểu nhầm thành công thức.
    if isinstance(value,str) and value.startswith(('=','+','-','@','\t','\r','\n')):
        return "'"+value
    return value

def export_all(db,cfg):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    paths=[]
    for skill in SKILLS:
        tables=TABLES[skill]
        levels={cfg['levels'][skill]}
        for table in tables:
            levels.update(r[0] for r in db.execute(f'SELECT DISTINCT level FROM {table}'))
        for level in cfg['level_scale']:
            if level not in levels:
                continue
            path=safe_path(cfg,skill.title(),level,'tracking.xlsx')
            path.parent.mkdir(parents=True,exist_ok=True)
            book=Workbook()
            book.remove(book.active)
            for table in tables:
                sheet=book.create_sheet(table[:31])
                query=f'SELECT * FROM {table} WHERE level=? ORDER BY date,id'
                if table=='writing_issue_events':
                    query='''SELECT e.*,i.issue_code,i.dimension,i.text FROM writing_issue_events e JOIN writing_issues i ON i.id=e.issue_id WHERE e.level=? ORDER BY e.date,e.id'''
                if table=='vocab_reviews':
                    query='''SELECT r.*,v.word FROM vocab_reviews r JOIN vocab_bank v ON v.id=r.word_id WHERE r.level=? ORDER BY r.date,r.id'''
                cursor=db.execute(query,(level,))
                sheet.append([col[0] for col in cursor.description])
                for record in cursor:
                    sheet.append([safe_cell(v) for v in record])
                if skill=='grammar' and table=='errors':
                    items=book.create_sheet('error_items')
                    cursor_items=db.execute('''SELECT * FROM error_items WHERE id IN (SELECT item_id FROM errors WHERE level=?) ORDER BY area,key''',(level,))
                    items.append([col[0] for col in cursor_items.description])
                    for record in cursor_items:
                        items.append([safe_cell(v) for v in record])
            for sheet in book:
                sheet.freeze_panes='A2'
                sheet.auto_filter.ref=sheet.dimensions
                for cell in sheet[1]:
                    cell.font=Font(color='FFFFFF',bold=True)
                    cell.fill=PatternFill('solid',fgColor='245A50')
                for column in sheet.columns:
                    width=min(60,max(12,max(len(str(cell.value or '')) for cell in column)+2))
                    sheet.column_dimensions[column[0].column_letter].width=width
                    for cell in column:
                        cell.alignment=Alignment(vertical='top',wrap_text=True)
            fd,temp=tempfile.mkstemp(prefix='.tracking-',suffix='.xlsx',dir=path.parent)
            os.close(fd)
            previous_tempdir=tempfile.tempdir
            private_temp=safe_path(cfg,'data','.tmp')
            private_temp.mkdir(parents=True,exist_ok=True)
            try:
                tempfile.tempdir=str(private_temp)
                book.save(temp)
                os.replace(temp,path)
                paths.append(path)
            except PermissionError:
                print(f'Excel đang mở, đóng file rồi chạy `python tracker.py export`: {path}')
            except OSError as exc:
                print(f'Chưa xuất được Excel {path}: {exc}. Dữ liệu vẫn ở DB; chạy export lại.')
            finally:
                tempfile.tempdir=previous_tempdir
                book.close()
                if os.path.exists(temp):
                    os.unlink(temp)
    return paths
