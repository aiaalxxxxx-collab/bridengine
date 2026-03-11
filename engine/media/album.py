""""Album Layout — 2-10 photos, smart grid."""


class AlbumLayout:
    @staticmethod
    def compute(count, container_w=400, container_h=300):
        if count == 1:
            return [(0, 0, container_w, container_h)]
        elif count == 2:
            hw = container_w // 2
            return [(0, 0, hw-1, container_h), (hw+1, 0, hw-1, container_h)]
        elif count == 3:
            hw = container_w // 2
            hh = container_h // 2
            return [(0, 0, hw-1, container_h), (hw+1, 0, hw-1, hh-1), (hw+1, hh+1, hw-1, hh-1)]
        elif count == 4:
            hw = container_w // 2
            hh = container_h // 2
            return [(0,0,hw-1,hh-1), (hw+1,0,hw-1,hh-1),
                    (0,hh+1,hw-1,hh-1), (hw+1,hh+1,hw-1,hh-1)]
        else:
            # 5-10: big top + grid bottom
            top_h = int(container_h * 0.6)
            bot_h = container_h - top_h - 2
            layouts = [(0, 0, container_w, top_h)]
            cols = min(count - 1, 4)
            cw = container_w // cols
            for i in range(min(count - 1, 4)):
                layouts.append((i*cw, top_h+2, cw-2, bot_h))
            return layouts
