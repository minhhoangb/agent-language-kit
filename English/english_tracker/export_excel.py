"""Excel chỉ là bản xuất xem/lọc, không đọc ngược vào DB."""
import os
import re
import tempfile
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from .utils import SKILLS

TABLES = dict(grammar=('errors', 'error_items', 'exercises'), writing=('writing_sessions', 'writing_issues', 'issue_events'), vocabulary=('vocab_bank', 'vocab_reviews'), reading=('reading_log',), listening=('listening_log',), speaking=('speaking_log',))
XML_ILLEGAL = re.compile(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')


def export_all(cfg, db):
    messages = []
    for skill in SKILLS:
        levels = set()
        for table in TABLES[skill]:
            clause = " WHERE module='grammar'" if table == 'exercises' else ''
            levels.update(r[0] for r in db.execute(f'SELECT DISTINCT level FROM {table}' + clause) if r[0])
        for level in sorted(levels):
            folder = Path(cfg['root']) / skill.title() / level
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / 'tracking.xlsx'
            workbook = Workbook()
            workbook.remove(workbook.active)
            for table in TABLES[skill]:
                sheet = workbook.create_sheet(table)
                clause = " AND module='grammar'" if table == 'exercises' else ''
                cursor = db.execute(f'SELECT * FROM {table} WHERE level=?' + clause, (level,))
                sheet.append([c[0] for c in cursor.description])
                for row in cursor:
                    # Clean only the XML representation; keep stored learner text intact.
                    sheet.append([XML_ILLEGAL.sub('', value) if isinstance(value, str) else value for value in row])
                    for cell in sheet[sheet.max_row]:
                        if isinstance(cell.value, str): cell.data_type = 's'
                sheet.freeze_panes = 'A2'
                sheet.auto_filter.ref = sheet.dimensions
                for cell in sheet[1]:
                    cell.font = Font(bold=True, color='FFFFFF')
                    cell.fill = PatternFill('solid', fgColor='245B78')
                for column in sheet.columns:
                    sheet.column_dimensions[column[0].column_letter].width = min(50, max(12, max(len(str(c.value or '')) for c in column) + 2))
            fd, name = tempfile.mkstemp(dir=folder, suffix='.xlsx')
            os.close(fd)
            try:
                workbook.save(name)
                os.replace(name, target)
                messages.append('Đã xuất ' + str(target))
            except PermissionError:
                messages.append(f'Excel đang mở, đóng file rồi chạy `python tracker.py export`: {target}')
            except OSError as exc:
                messages.append(f'Chưa xuất được {target}: {exc}. Dữ liệu DB đã giữ nguyên.')
            finally:
                workbook.close()
                Path(name).unlink(missing_ok=True)
    return messages
