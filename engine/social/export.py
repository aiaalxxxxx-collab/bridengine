"""
engine/social/export.py — BOSS 42: Export chat to JSON/HTML/TXT
"""
import json, time

class ChatExporter:
    def __init__(self, db):
        self.db = db

    def export_json(self, peer, output_path):
        msgs = self._get_messages(peer)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(msgs, f, ensure_ascii=False, indent=2)
        return output_path

    def export_txt(self, peer, output_path):
        msgs = self._get_messages(peer)
        with open(output_path, 'w', encoding='utf-8') as f:
            for m in msgs:
                ts = time.strftime('%Y-%m-%d %H:%M', time.localtime(m['ts']))
                f.write(f"[{ts}] {m['sender']}: {m['text']}\n")
        return output_path

    def export_html(self, peer, output_path):
        msgs = self._get_messages(peer)
        html = ['<html><head><meta charset="utf-8"><style>',
                'body{font-family:sans-serif;max-width:700px;margin:auto}',
                '.msg{padding:8px;margin:4px 0;border-radius:8px;background:#f0f0f5}',
                '.ts{color:#888;font-size:12px}',
                '</style></head><body><h1>Chat Export</h1>']
        for m in msgs:
            ts = time.strftime('%Y-%m-%d %H:%M', time.localtime(m['ts']))
            html.append(f'<div class="msg"><b>{m["sender"]}</b> '
                       f'<span class="ts">{ts}</span><br>{m["text"]}</div>')
        html.append('</body></html>')
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(html))
        return output_path

    def _get_messages(self, peer):
        rows = self.db.query(
            "SELECT mid,sender,text,ts FROM messages WHERE peer=? ORDER BY ts",
            (peer,))
        return [{'mid': r[0].hex() if isinstance(r[0],bytes) else r[0],
                 'sender': r[1].hex() if isinstance(r[1],bytes) else r[1],
                 'text': r[2], 'ts': r[3]} for r in rows]