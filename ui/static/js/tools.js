// أدوات السبورة العشر. لا يُنفَّذ أي كود قادم من النموذج: فقط هذه الدوال.
(() => {
    const NS = "http://www.w3.org/2000/svg";
    const board = document.getElementById("board");
    const COLORS = {
        black: "#111827", red: "#dc2626", blue: "#2563eb",
        green: "#16a34a", orange: "#ea580c", purple: "#7c3aed",
    };

    const num = (v, fallback) => (Number.isFinite(Number(v)) ? Number(v) : fallback);
    const color = (v) => COLORS[v] || COLORS.black;

    function el(tag, attrs, parent = board) {
        const node = document.createElementNS(NS, tag);
        for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
        parent.appendChild(node);
        return node;
    }

    function text(content, x, y, size, fill, extra = {}, parent = board) {
        const lines = String(content ?? "").split("\n");
        const node = el("text", {
            x, y, fill, "font-size": size, "text-anchor": "middle",
            "font-family": "Segoe UI, Tahoma, sans-serif",
            direction: /[\u0600-\u06FF]/.test(String(content)) ? "rtl" : "ltr", ...extra,
        }, parent);
        lines.forEach((line, i) => {
            el("tspan", { x, dy: i ? size * 1.3 : 0 }, node).textContent = line;
        });
        // لا نترك النص يخرج من السبورة
        const bounds = node.getBBox();
        const shift = bounds.x < 10 ? 10 - bounds.x : Math.min(0, 990 - bounds.x - bounds.width);
        if (shift) [node, ...node.children].forEach((n) => n.setAttribute("x", Number(x) + shift));
    }

    function line(a) {
        return el("line", {
            x1: num(a.x1, 100), y1: num(a.y1, 100), x2: num(a.x2, 400), y2: num(a.y2, 100),
            stroke: color(a.color), "stroke-width": 3, "stroke-linecap": "round",
        });
    }

    let axes = { x_min: -10, x_max: 10, y_min: -10, y_max: 10 };
    const area = { left: 80, right: 920, top: 50, bottom: 550 };
    const px = (x) => area.left + (x - axes.x_min) / (axes.x_max - axes.x_min) * (area.right - area.left);
    const py = (y) => area.bottom - (y - axes.y_min) / (axes.y_max - axes.y_min) * (area.bottom - area.top);
    const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi);

    const TOOLS = {
        // 1
        write_text(a) {
            const size = clamp(num(a.size, 28), 10, 90);
            // Wrap long lines and keep them inside the board
            const lines = String(a.text ?? "").split("\n")
                .map((line) => wrap(line, Math.floor(900 / (size * 0.55)))).join("\n");
            const half = Math.min(470, Math.max(...lines.split("\n").map((l) => l.length)) * size * 0.28);
            text(lines, clamp(num(a.x, 500), 20 + half, 980 - half), num(a.y, 80), size, color(a.color));
        },
        // 2
        write_equation(a) {
            text(a.equation, num(a.x, 500), num(a.y, 300), 40, color(a.color),
                 { "font-family": "Cambria Math, Times New Roman, serif", direction: "ltr" });
        },
        // 3
        draw_shape(a) {
            const x = num(a.x, 350), y = num(a.y, 200), w = num(a.width, 300), h = num(a.height, 200);
            const style = { fill: "none", stroke: color(a.color), "stroke-width": 3, "stroke-linejoin": "round" };
            if (a.shape === "circle") {
                el("ellipse", { cx: x + w / 2, cy: y + h / 2, rx: Math.abs(w / 2), ry: Math.abs(h / 2), ...style });
            } else if (a.shape === "triangle") {
                el("polygon", { points: `${x + w / 2},${y} ${x + w},${y + h} ${x},${y + h}`, ...style });
            } else {
                el("rect", { x, y, width: Math.abs(w), height: Math.abs(h), ...style });
            }
        },
        // 4
        draw_line(a) {
            line(a);
        },
        // 5
        draw_arrow(a) {
            const l = line(a);
            const [x1, y1, x2, y2] = ["x1", "y1", "x2", "y2"].map((k) => Number(l.getAttribute(k)));
            const angle = Math.atan2(y2 - y1, x2 - x1);
            const p = (d) => `${x2 - 18 * Math.cos(angle + d)},${y2 - 18 * Math.sin(angle + d)}`;
            el("polygon", { points: `${x2},${y2} ${p(0.45)} ${p(-0.45)}`, fill: color(a.color) });
        },
        // 6
        draw_axes(a) {
            const next = {
                x_min: num(a.x_min, -10), x_max: num(a.x_max, 10),
                y_min: num(a.y_min, -10), y_max: num(a.y_max, 10),
            };
            if (next.x_min >= next.x_max || next.y_min >= next.y_max) return;
            axes = next;
            const ox = px(clamp(0, axes.x_min, axes.x_max));
            const oy = py(clamp(0, axes.y_min, axes.y_max));
            const c = COLORS.black;
            line({ x1: area.left, y1: oy, x2: area.right, y2: oy });
            line({ x1: ox, y1: area.bottom, x2: ox, y2: area.top });
            for (let i = 0; i <= 10; i++) {
                const x = axes.x_min + (axes.x_max - axes.x_min) * i / 10;
                const y = axes.y_min + (axes.y_max - axes.y_min) * i / 10;
                el("line", { x1: px(x), x2: px(x), y1: oy - 6, y2: oy + 6, stroke: c });
                el("line", { y1: py(y), y2: py(y), x1: ox - 6, x2: ox + 6, stroke: c });
                if (Math.abs(px(x) - ox) > 5) text(+x.toFixed(2), px(x), oy + 26, 16, c);
                if (Math.abs(py(y) - oy) > 5) text(+y.toFixed(2), ox - 28, py(y) + 5, 16, c);
            }
        },
        // 7
        plot_points(a) {
            const pts = (Array.isArray(a.points) ? a.points : [])
                .filter((p) => Array.isArray(p) && Number.isFinite(+p[0]) && Number.isFinite(+p[1]))
                .slice(0, 500)
                .map((p) => [px(+p[0]), py(+p[1])]);
            const c = color(a.color || "blue");
            if (a.connect && pts.length > 1) {
                el("polyline", { points: pts.join(" "), fill: "none", stroke: c, "stroke-width": 3 });
            }
            pts.forEach(([cx, cy]) => el("circle", { cx, cy, r: 6, fill: c }));
        },
        // 8
        draw_table(a) {
            const rows = (Array.isArray(a.rows) ? a.rows : []).filter(Array.isArray).slice(0, 15);
            const cols = Math.min(Math.max(0, ...rows.map((r) => r.length)), 8);
            if (!cols) return;
            const x = num(a.x, 100), y = num(a.y, 100);
            const w = Math.min(190, (1000 - x - 20) / cols), h = 46;
            rows.forEach((row, r) => {
                for (let i = 0; i < cols; i++) {
                    el("rect", { x: x + i * w, y: y + r * h, width: w, height: h,
                                 fill: r ? "#ffffff" : "#e2e8f0", stroke: "#475569" });
                    text(row[i], x + i * w + w / 2, y + r * h + 30, 20, COLORS.black,
                         r ? {} : { "font-weight": "bold" });
                }
            });
        },
        // 9
        show_image(a) {
            if (!/^https:\/\//i.test(String(a.url))) return;
            el("image", { href: a.url, x: num(a.x, 250), y: num(a.y, 100),
                          width: num(a.width, 500), height: num(a.height, 400) });
        },
        // 10
        clear_board() {
            board.replaceChildren();
        },
    };

    // ---------- أدوات تفاعلية وتعليمية (تأخذ السبورة كاملة) ----------
    const list = (v, max) => (Array.isArray(v) ? v : []).slice(0, max);
    const INK = COLORS.black, PALETTE = ["#2563eb", "#16a34a", "#ea580c", "#7c3aed", "#dc2626", "#0891b2"];

    // يقسم النص الطويل إلى أسطر
    function wrap(value, size = 40) {
        return String(value ?? "").split(" ").reduce((lines, word) => {
            const last = lines[lines.length - 1];
            if (last && (last + " " + word).length <= size) lines[lines.length - 1] += " " + word;
            else lines.push(word);
            return lines;
        }, []).slice(0, 3).join("\n");
    }
    const title = (a) => a.title && text(wrap(a.title, 55), 500, 55, 30, COLORS.blue, { "font-weight": "bold" });
    const box = (x, y, w, h, parent = board, stroke = "#475569") =>
        el("rect", { x, y, width: w, height: h, rx: 14, fill: "#ffffff", stroke, "stroke-width": 2 }, parent);
    const clickable = (action) => {
        const g = el("g", { cursor: "pointer" });
        g.addEventListener("click", () => action(g));
        return g;
    };

    Object.assign(TOOLS, {
        ask_quiz(a) {
            let done = false;
            const options = list(a.options, 4);
            text(wrap(a.question, 50), 500, 80, 30, INK, { "font-weight": "bold" });
            const rects = options.map((option, i) => {
                const y = 190 + i * 95;
                const g = clickable(() => {
                    const right = i === num(a.answer, 0);
                    if (done || !window.studentAnswer?.(`${right ? "✓" : "✗"} ${option}`)) return;
                    done = true;
                    rects[i].setAttribute("fill", right ? COLORS.green : COLORS.red);
                    rects[num(a.answer, 0)]?.setAttribute("fill", COLORS.green);
                });
                const rect = box(200, y, 600, 72, g);
                text(wrap(option, 48), 500, y + 44, 24, INK, {}, g);
                return rect;
            });
        },
        flashcard(a) {
            let back = false;
            const g = clickable(() => {
                back = !back;
                g.querySelector("text").remove();
                face();
            });
            const face = () => text(wrap(back ? a.back : a.front, 32), 500, 300, 36, back ? COLORS.green : INK, {}, g);
            title(a);
            box(200, 150, 600, 300, g);
            face();
            text("↻", 500, 500, 34, COLORS.blue);
        },
        draw_steps(a) {
            title(a);
            list(a.steps, 5).forEach((step, i) => {
                const y = 105 + i * 95;
                box(120, y, 760, 76);
                el("circle", { cx: 170, cy: y + 38, r: 22, fill: PALETTE[i] });
                text(i + 1, 170, y + 46, 22, "#f8fafc");
                text(wrap(step, 55), 530, y + 46, 23, INK);
            });
        },
        draw_bar_chart(a) {
            title(a);
            const values = list(a.values, 8).map((v) => Math.max(0, num(v, 0)));
            const max = Math.max(1, ...values), w = 800 / (values.length || 1);
            line({ x1: 100, y1: 500, x2: 900, y2: 500 });
            values.forEach((v, i) => {
                const h = v / max * 360, x = 100 + i * w;
                el("rect", { x: x + w * .2, y: 500 - h, width: w * .6, height: h, rx: 6, fill: PALETTE[i % 6] });
                text(v, x + w / 2, 488 - h, 20, INK);
                text(wrap(list(a.labels, 8)[i], 12), x + w / 2, 530, 18, INK);
            });
        },
        draw_pie_chart(a) {
            title(a);
            const values = list(a.values, 6).map((v) => Math.max(0, num(v, 0)));
            const total = values.reduce((s, v) => s + v, 0);
            if (!total) return;
            let angle = -Math.PI / 2;
            const point = (t) => `${360 + 200 * Math.cos(t)},${330 + 200 * Math.sin(t)}`;
            values.forEach((v, i) => {
                const next = angle + Math.min(v / total, .9999) * 2 * Math.PI;
                el("path", { d: `M360,330 L${point(angle)} A200,200 0 ${next - angle > Math.PI ? 1 : 0} 1 ${point(next)} Z`,
                             fill: PALETTE[i], stroke: PALETTE[i] });
                angle = next;
                el("rect", { x: 640, y: 180 + i * 55, width: 28, height: 28, rx: 6, fill: PALETTE[i] });
                text(`${list(a.labels, 6)[i] ?? ""} ${Math.round(v / total * 100)}%`, 800, 202 + i * 55, 22, INK);
            });
        },
        draw_number_line(a) {
            title(a);
            const min = num(a.min, 0), max = num(a.max, 10);
            if (max <= min) return;
            const at = (v) => 100 + (v - min) / (max - min) * 800;
            line({ x1: 80, y1: 320, x2: 920, y2: 320 });
            for (let i = 0; i <= 10; i++) {
                const v = min + (max - min) * i / 10;
                el("line", { x1: at(v), x2: at(v), y1: 308, y2: 332, stroke: INK });
                text(+v.toFixed(2), at(v), 365, 20, INK);
            }
            list(a.marks, 8).map(Number).filter((v) => v >= min && v <= max).forEach((v) => {
                el("circle", { cx: at(v), cy: 320, r: 11, fill: COLORS.red });
                text(v, at(v), 285, 24, COLORS.red);
            });
        },
        draw_timeline(a) {
            title(a);
            const events = list(a.events, 5).filter(Array.isArray), w = 860 / (events.length || 1);
            line({ x1: 60, y1: 300, x2: 940, y2: 300 });
            events.forEach(([date, label], i) => {
                const x = 70 + w * (i + .5);
                el("circle", { cx: x, cy: 300, r: 12, fill: PALETTE[i] });
                text(date, x, 260, 26, PALETTE[i], { "font-weight": "bold" });
                text(wrap(label, 16), x, 350, 20, INK);
            });
        },
        draw_mind_map(a) {
            const branches = list(a.branches, 6);
            branches.forEach((branch, i) => {
                const t = i / branches.length * 2 * Math.PI - Math.PI / 2;
                const x = 500 + 330 * Math.cos(t), y = 300 + 220 * Math.sin(t);
                el("line", { x1: 500, y1: 300, x2: x, y2: y, stroke: PALETTE[i], "stroke-width": 3 });
                box(x - 105, y - 40, 210, 80, board, PALETTE[i]);
                text(wrap(branch, 18), x, y + 6, 20, INK);
            });
            box(370, 250, 260, 100, board, COLORS.blue);
            text(wrap(a.center, 20), 500, 308, 26, INK, { "font-weight": "bold" });
        },
        start_timer(a) {
            title(a);
            let left = clamp(Math.round(num(a.seconds, 60)), 5, 600);
            const show = () => `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
            el("circle", { cx: 500, cy: 320, r: 170, fill: "none", stroke: COLORS.blue, "stroke-width": 8 });
            const g = el("g", {});
            text(show(), 500, 350, 90, INK, {}, g);
            const tick = setInterval(() => {
                if (!g.isConnected) return clearInterval(tick);
                left--;
                g.replaceChildren();
                text(show(), 500, 350, 90, left > 5 ? INK : COLORS.red, {}, g);
                if (!left) clearInterval(tick);
            }, 1000);
        },
    });
    // A slide with automatic layout: title, up to 4 points, optional example
    TOOLS.show_slide = (a) => {
        const rtl = /[\u0600-\u06FF]/.test(`${a.title} ${a.points}`);
        const edge = rtl ? 930 : 70, side = rtl ? -1 : 1;
        const start = { "text-anchor": "start", direction: rtl ? "rtl" : "ltr" };
        const pens = [COLORS.blue, COLORS.red, COLORS.green, INK];
        const line = (y, x1, x2, c) => el("line", { x1, y1: y, x2, y2: y, stroke: c, "stroke-width": 4, "stroke-linecap": "round" });
        // Like a real board: blue title, red underline, numbered black points
        text(wrap(a.title, 48), 500, 62, 36, COLORS.blue, { "font-weight": "bold", direction: rtl ? "rtl" : "ltr" });
        line(105, 300, 700, COLORS.red);
        list(a.points, 4).forEach((point, i) => {
            const y = 165 + i * 72;
            el("circle", { cx: edge + side * 18, cy: y - 9, r: 19, fill: "none", stroke: pens[i], "stroke-width": 3 });
            text(i + 1, edge + side * 18, y - 1, 22, pens[i], { "font-weight": "bold" });
            text(wrap(point, 60), edge + side * 54, y, 26, INK, start);
        });
        if (a.key) text(wrap(`★ ${a.key}`, 62), 500, 455, 27, COLORS.red, { "font-weight": "bold" });
        if (a.example) {
            el("rect", { x: 70, y: 490, width: 860, height: 92, rx: 16, fill: "none", stroke: COLORS.green, "stroke-width": 3 });
            text(wrap(a.example, 64), 500, 530, 25, COLORS.green, { direction: rtl ? "rtl" : "ltr" });
        }
    };
    const FULL = ["show_slide", "ask_quiz", "flashcard", "draw_steps", "draw_bar_chart", "draw_pie_chart",
                  "draw_number_line", "draw_timeline", "draw_mind_map", "start_timer"];

    // ---------- 15 interactive tools ----------
    const report = (ok, label) => !!window.studentAnswer?.(`${ok ? "✓" : "✗"} ${label}`);
    const mix = (items) => items.map((v) => [Math.random(), v]).sort((a, b) => a[0] - b[0]).map((p) => p[1]);
    const heading = (value) => text(wrap(value, 52), 500, 60, 28, INK, { "font-weight": "bold" });
    const fill = (rect, c) => rect.setAttribute("fill", c);
    const GOOD = "#bbf7d0", BAD = "#fecaca", PICK = "#bfdbfe";

    function button(label, x, y, w, h, action, size = 24) {
        const g = clickable(() => action(rect, g));
        const rect = box(x, y, w, h, g);
        text(wrap(label, Math.max(6, Math.floor(w / 13))), x + w / 2, y + h / 2 + 8, size, INK, {}, g);
        return rect;
    }
    // Buttons centered in rows
    function grid(labels, top, cols, action, h = 72) {
        const w = Math.min(280, 880 / cols - 16), left = 500 - (cols * (w + 16) - 16) / 2;
        return labels.map((label, i) => button(label, left + (i % cols) * (w + 16),
            top + Math.floor(i / cols) * (h + 14), w, h, (rect) => action(i, rect), 22));
    }

    const INTERACTIVE = {
        true_false(a) {
            let done = false;
            heading(a.statement);
            const truth = a.answer === true || a.answer === "true";
            const labels = /[\u0600-\u06FF]/.test(a.statement) ? ["صحيح", "خطأ"] : ["True", "False"];
            grid(labels, 250, 2, (i, rect) => {
                const ok = (i === 0) === truth;
                if (done || !report(ok, `${a.statement}: ${labels[i]}`)) return;
                done = true;
                fill(rect, ok ? GOOD : BAD);
            }, 120);
        },
        multi_select(a) {
            const options = list(a.options, 6), chosen = new Set(), answers = list(a.answers, 6).map(Number);
            let done = false;
            heading(a.question);
            grid(options, 160, 2, (i, rect) => {
                if (done) return;
                chosen.has(i) ? chosen.delete(i) : chosen.add(i);
                fill(rect, chosen.has(i) ? PICK : "#ffffff");
            });
            button("✓", 420, 490, 160, 70, (rect) => {
                const ok = chosen.size === answers.length && answers.every((i) => chosen.has(i));
                if (done || !chosen.size || !report(ok, [...chosen].map((i) => options[i]).join(", "))) return;
                done = true;
                fill(rect, ok ? GOOD : BAD);
            }, 32);
        },
        order_items(a) {
            const correct = list(a.items, 6).map(String), picked = [];
            const shown = mix(correct);
            heading(a.question);
            grid(shown, 180, 2, (i, rect) => {
                if (picked.includes(i) || picked.length === shown.length) return;
                picked.push(i);
                fill(rect, PICK);
                text(picked.length, rect.x.baseVal.value + 30, rect.y.baseVal.value + 44, 26, COLORS.blue);
                if (picked.length < shown.length) return;
                const result = picked.map((n) => shown[n]);
                report(result.every((v, n) => v === correct[n]), result.join(" ← "));
            });
        },
        match_pairs(a) {
            const pairs = list(a.pairs, 5).filter(Array.isArray);
            const right = mix(pairs.map((p, i) => i));
            let first = null, found = 0, mistakes = 0;
            heading(a.title);
            pairs.forEach((pair, i) => button(pair[0], 110, 120 + i * 90, 340, 72, (rect) => {
                if (rect.dataset.done) return;
                if (first) fill(first.rect, "#ffffff");
                first = { i, rect };
                fill(rect, PICK);
            }, 22));
            right.forEach((index, row) => button(pairs[index][1], 550, 120 + row * 90, 340, 72, (rect) => {
                if (!first || rect.dataset.done) return;
                if (first.i !== index) { mistakes++; return fill(first.rect, BAD); }
                [rect, first.rect].forEach((r) => { fill(r, GOOD); r.dataset.done = "1"; });
                first = null;
                if (++found === pairs.length) report(true, `${a.title} (${mistakes} ✗)`);
            }, 22));
        },
        fill_blank(a) {
            const options = list(a.options, 4);
            let done = false;
            heading(a.sentence);
            grid(options, 260, 2, (i, rect) => {
                const ok = i === num(a.answer, 0);
                if (done || !report(ok, String(a.sentence).replace(/_+/, options[i]))) return;
                done = true;
                fill(rect, ok ? GOOD : BAD);
            }, 90);
        },
        sort_groups(a) {
            const groups = list(a.groups, 2), items = list(a.items, 8).filter(Array.isArray);
            let current = null, placed = 0, mistakes = 0;
            heading(a.title);
            const cards = grid(items.map((v) => v[0]), 110, 4, (i, rect) => {
                if (rect.dataset.done) return;
                if (current) fill(current.rect, "#ffffff");
                current = { i, rect };
                fill(rect, PICK);
            }, 64);
            groups.forEach((name, g) => button(name, 110 + g * 420, 420, 360, 140, () => {
                if (!current) return;
                const ok = num(items[current.i][1], 0) === g;
                fill(cards[current.i], ok ? GOOD : BAD);
                if (!ok) { mistakes++; return; }
                current.rect.dataset.done = "1";
                current = null;
                if (++placed === items.length) report(true, `${a.title} (${mistakes} ✗)`);
            }, 28));
        },
        memory_game(a) {
            const pairs = list(a.pairs, 6).filter(Array.isArray);
            const cards = mix(pairs.flatMap((p, i) => [[p[0], i], [p[1], i]]));
            let open = [], found = 0;
            heading(a.title);
            const rects = grid(cards.map(() => "?"), 130, 4, (i, rect) => {
                if (rect.dataset.done || open.length === 2 || open.includes(i)) return;
                const label = rect.parentNode.querySelector("text");
                label.textContent = cards[i][0];
                open.push(i);
                if (open.length < 2) return;
                const [x, y] = open;
                if (cards[x][1] === cards[y][1]) {
                    [x, y].forEach((n) => { fill(rects[n], GOOD); rects[n].dataset.done = "1"; });
                    open = [];
                    if (++found === pairs.length) report(true, a.title);
                } else {
                    setTimeout(() => {
                        open.forEach((n) => (rects[n].parentNode.querySelector("text").textContent = "?"));
                        open = [];
                    }, 900);
                }
            }, 110);
        },
        reveal_cards(a) {
            const cards = list(a.cards, 6).filter(Array.isArray);
            heading(a.title);
            grid(cards.map((c) => c[0]), 160, 3, (i, rect) => {
                const g = rect.parentNode;
                g.querySelector("text").remove();
                fill(rect, PICK);
                text(wrap(cards[i][1], 20), +rect.getAttribute("x") + +rect.getAttribute("width") / 2,
                     +rect.getAttribute("y") + 80, 22, INK, {}, g);
            }, 160);
        },
        step_by_step(a) {
            const steps = list(a.steps, 5);
            let n = 0;
            heading(a.title);
            button("▼", 440, 525, 120, 60, () => {
                if (n >= steps.length) return;
                box(120, 105 + n * 82, 760, 70);
                text(wrap(steps[n], 60), 500, 147 + n * 82, 22, INK);
                n++;
            });
        },
        function_explorer(a) {
            let m = num(a.a, 1), b = num(a.b, 0);
            heading(a.title || "y = a·x + b");
            el("line", { x1: 100, y1: 300, x2: 700, y2: 300, stroke: INK });
            el("line", { x1: 400, y1: 100, x2: 400, y2: 500, stroke: INK });
            const g = el("g", {});
            const draw = () => {
                g.replaceChildren();
                const points = [];
                for (let x = -10; x <= 10; x += 0.25) {
                    const y = m * x + b;
                    if (Math.abs(y) <= 10) points.push(`${400 + x * 30},${300 - y * 20}`);
                }
                el("polyline", { points: points.join(" "), fill: "none", stroke: COLORS.blue, "stroke-width": 4 }, g);
                text(`y = ${m}x + ${b}`, 850, 160, 28, INK, { direction: "ltr" }, g);
            };
            draw();
            [["a +", 1, 0], ["a −", -1, 0], ["b +", 0, 1], ["b −", 0, -1]].forEach(([label, dm, db], i) =>
                button(label, 750 + (i % 2) * 105, 220 + Math.floor(i / 2) * 85, 95, 70, () => {
                    m += dm;
                    b += db;
                    draw();
                }));
        },
        number_pad(a) {
            let value = "", done = false;
            heading(a.question);
            const screen = el("g", {});
            const show = () => {
                screen.replaceChildren();
                text(value || "_", 500, 150, 44, COLORS.blue, { direction: "ltr" }, screen);
            };
            show();
            const keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "-", "0", ".", "⌫", "✓"];
            grid(keys, 190, 3, (i) => {
                if (done) return;
                if (keys[i] === "✓") {
                    if (value) done = report(Number(value) === Number(a.answer), `${a.question} = ${value}`);
                    return;
                }
                value = keys[i] === "⌫" ? value.slice(0, -1) : (value + keys[i]).slice(0, 10);
                show();
            }, 62);
        },
        find_error(a) {
            let done = false;
            heading(a.question);
            grid(list(a.parts, 5), 130, 1, (i, rect) => {
                const ok = i === num(a.wrong, 0);
                if (done || !report(ok, list(a.parts, 5)[i])) return;
                done = true;
                fill(rect, ok ? GOOD : BAD);
            }, 70);
        },
        estimate_line(a) {
            const min = num(a.min, 0), max = num(a.max, 100);
            if (max <= min) return;
            let done = false;
            heading(a.question);
            text(min, 100, 380, 24, INK);
            text(max, 900, 380, 24, INK);
            const g = clickable(() => {});
            el("rect", { x: 100, y: 290, width: 800, height: 40, rx: 20, fill: "#e2e8f0" }, g);
            g.addEventListener("click", (event) => {
                const p = new DOMPoint(event.clientX, event.clientY).matrixTransform(board.getScreenCTM().inverse());
                const x = clamp(p.x, 100, 900);
                const value = +(min + (x - 100) / 800 * (max - min)).toFixed(1);
                const ok = Math.abs(value - num(a.answer, min)) <= (max - min) * 0.05;
                if (done || !report(ok, `${a.question} ≈ ${value}`)) return;
                done = true;
                el("circle", { cx: x, cy: 310, r: 18, fill: ok ? COLORS.green : COLORS.red });
                text(value, x, 260, 28, INK);
            });
        },
        random_question(a) {
            const questions = list(a.questions, 10);
            heading(a.title);
            const g = el("g", {});
            button("🎲", 420, 450, 160, 90, () => {
                g.replaceChildren();
                text(wrap(questions[Math.floor(Math.random() * questions.length)], 45), 500, 270, 34, INK, {}, g);
            }, 44);
        },
        self_rating(a) {
            let done = false;
            heading(a.question);
            const faces = ["😟 1", "🙁 2", "😐 3", "🙂 4", "😄 5"];
            const rects = grid(faces, 260, 5, (i) => {
                if (done || !window.studentAnswer?.(`${a.question}: ${i + 1}/5`)) return;
                done = true;
                fill(rects[i], PICK);
            }, 120);
        },
    };
    Object.assign(TOOLS, INTERACTIVE);
    FULL.push(...Object.keys(INTERACTIVE));

    // ---------- pointer and IELTS exam tools ----------
    TOOLS.point_at = (a) => {
        // Find the written item by its text, so the position is exact
        const plain = (value) => String(value).replace(/\s+/g, "");
        const item = a.find && [...board.querySelectorAll("text")]
            .find((node) => plain(node.textContent).includes(plain(a.find)));
        const found = item?.getBBox();
        const x = clamp(found ? found.x + found.width / 2 : num(a.x, 500), 30, 970);
        const y = clamp(found ? found.y + found.height / 2 : num(a.y, 300), 30, 570);
        board.querySelectorAll(".pointer").forEach((node) => node.remove());
        const hand = el("text", { class: "pointer", x, y: y + 75, "font-size": 54, "text-anchor": "middle" });
        hand.textContent = "👆";
        hand.animate([{ transform: "translateY(0)" }, { transform: "translateY(-12px)" }, { transform: "translateY(0)" }],
                     { duration: 700, iterations: 10 });
        const ring = el("circle", { class: "pointer", cx: x, cy: y, r: 30, fill: "none", stroke: COLORS.red, "stroke-width": 5 });
        ring.animate([{ opacity: 1 }, { opacity: 0.2 }, { opacity: 1 }], { duration: 900, iterations: 8 });
        if (a.label) text(wrap(a.label, 30), x, y > 90 ? y - 44 : y + 60, 24, COLORS.red);
    };

    function html(tag, content = "", style = "", parent) {
        const node = document.createElement(tag);
        node.textContent = content;
        node.style.cssText = style;
        parent?.appendChild(node);
        return node;
    }

    function panel(exam = false) {
        const frame = el("foreignObject", { x: 20, y: 15, width: 960, height: 570 });
        if (exam) frame.classList.add("exam");
        return html("div", "", "height:570px;overflow:auto;direction:ltr;color:#111827;font:19px/1.6 sans-serif;padding:8px 16px 150px", frame);  // room under the last button for the floating call window
    }

    function countdown(label, seconds, done) {
        const end = Date.now() + seconds * 1000;
        const tick = () => {
            const left = Math.max(0, Math.ceil((end - Date.now()) / 1000));
            label.textContent = `⏱ ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
            if (!left || !label.isConnected) {
                clearInterval(timer);
                if (label.isConnected) done?.();
            }
        };
        const timer = setInterval(tick, 500);
        tick();
        return timer;
    }

    // Send a finished sheet; if the page is busy it stays open and keeps blocking
    function sendSheet(box, button, message) {
        box.parentNode.classList.remove("exam");
        if (window.studentAnswer?.(message)) button.disabled = true;
        else box.parentNode.classList.add("exam");
    }

    // Questions with options become lists, others become text fields
    function answerForm(box, questions, name, seconds) {
        const clock = html("b", "", "position:sticky;top:0;display:block;background:#fff", box);
        const fields = list(questions, 14).map((item, i) => {
            const row = html("label", `${i + 1}. ${item?.q ?? item}`, "display:block;margin:12px 0", box);
            const field = html(item?.options ? "select" : "input", "", "display:block;width:70%;font:inherit;padding:4px", row);
            if (item?.options) ["", ...item.options].forEach((v) => field.add(new Option(v, v)));
            return field;
        });
        const button = html("button", "Submit answers", "font:inherit;padding:8px 24px", box);
        const submit = () => sendSheet(box, button, `IELTS ${name} answers: `
            + fields.map((f, i) => `${i + 1}) ${f.value || "-"}`).join("; "));
        button.onclick = submit;
        countdown(clock, seconds, submit);
    }

    TOOLS.ielts_reading = (a) => {
        const box = panel(true);
        html("h2", a.title || "Reading", "", box);
        html("p", a.passage, "white-space:pre-wrap", box);
        answerForm(box, a.questions, "Reading", num(a.minutes, 20) * 60);
    };

    TOOLS.ielts_listening = (a) => {
        const box = panel(true);
        html("h2", a.title || "Listening", "", box);
        const play = html("button", "▶ Play recording (once only)", "font:inherit;padding:8px 24px", box);
        play.onclick = () => {
            play.disabled = true;
            // Short sentences: browsers cut off long utterances
            String(a.script).match(/[^.!?\n]+[.!?]?/g)?.forEach((line) => {
                const speech = new SpeechSynthesisUtterance(line);
                speech.lang = "en-GB";
                speech.rate = 0.95;
                speechSynthesis.speak(speech);
            });
        };
        answerForm(box, a.questions, "Listening", num(a.minutes, 10) * 60);
    };

    TOOLS.ielts_writing = (a) => {
        const box = panel(true);
        const clock = html("b", "", "", box);
        html("p", a.task, "white-space:pre-wrap", box);
        const area = html("textarea", "", "width:100%;height:280px;font:inherit", box);
        area.spellcheck = false;
        const count = html("div", `0 / ${num(a.min_words, 250)} words`, "", box);
        const words = () => area.value.trim().split(/\s+/).filter(Boolean).length;
        area.oninput = () => (count.textContent = `${words()} / ${num(a.min_words, 250)} words`);
        const button = html("button", "Submit essay", "font:inherit;padding:8px 24px", box);
        const submit = () => sendSheet(box, button, `IELTS Writing (${words()} words):\n${area.value}`);
        button.onclick = submit;
        countdown(clock, num(a.minutes, 40) * 60, submit);
    };

    TOOLS.ielts_speaking = (a) => {
        const box = panel(true);
        html("h2", a.topic, "", box);
        list(a.bullets, 5).forEach((b) => html("p", `• ${b}`, "", box));
        const clock = html("h2", "", "", box);
        const note = html("p", "Preparation time", "", box);
        window.holdSpeech = null;
        countdown(clock, num(a.prep, 60), () => {
            note.textContent = "Speak now (turn the microphone on)";
            // Keep the whole talk and send it once, so pauses do not interrupt
            const talk = (window.holdSpeech = { card: box, words: [] });
            const done = html("button", "Finish speaking", "font:inherit;padding:8px 24px", box);
            const finish = () => {
                const said = talk.words.join(" ") || "(no speech captured)";
                if (window.holdSpeech !== talk || !window.studentAnswer?.(`IELTS Speaking Part 2: ${said}`)) return;
                window.holdSpeech = null;
                done.disabled = true;
                box.parentNode.classList.remove("exam");
                note.textContent = "Sent to the examiner";
            };
            done.onclick = finish;
            countdown(clock, num(a.talk, 120), finish);
        });
    };

    TOOLS.ielts_result = (a) => {
        const box = panel();
        html("h2", "Estimated band (practice, not official)", "", box);
        ["listening", "reading", "writing", "speaking", "overall"].forEach((k) =>
            a[k] !== undefined && html("p", `${k.toUpperCase()}: ${a[k]}`, "font-size:26px", box));
        html("p", a.advice, "white-space:pre-wrap", box);
        if (["listening", "reading", "writing", "speaking"].some((k) => a[k] === undefined)) return;
        const get = html("button", "🎓 Get my certificate", "font:inherit;padding:10px 28px", box);
        get.onclick = () => {
            window.runTool("clear_board");
            window.runTool("ielts_certificate", a);
        };
    };

    // Practice certificate from SaiA Teacher: print it or save it as a PNG image
    TOOLS.ielts_certificate = async (a) => {
        const blue = "#12306b", gold = "#b08d3e";
        // The logo is embedded so it also appears in the printed and saved copies
        const logo = await fetch("/static/img/logo.png").then((r) => r.blob()).then((blob) => new Promise((done) => {
            const reader = new FileReader();
            reader.onload = () => done(reader.result);
            reader.readAsDataURL(blob);
        })).catch(() => null);
        const level = [[8.5, "C2"], [7, "C1"], [5.5, "B2"], [4, "B1"], [0, "A2"]].find(([min]) => a.overall >= min)?.[1] || "-";
        const band = (v) => (typeof v === "number" ? v.toFixed(1) : "-");

        el("rect", { x: 10, y: 10, width: 980, height: 580, fill: "#ffffff", stroke: blue, "stroke-width": 10 });
        el("rect", { x: 26, y: 26, width: 948, height: 548, fill: "none", stroke: gold, "stroke-width": 2 });
        if (logo) el("image", { href: logo, x: 50, y: 45, width: 80, height: 80 });
        text("SaiA Teacher", 500, 68, 24, blue, { "font-weight": "bold" });
        text("IELTS Practice Certificate", 500, 118, 40, blue, { "font-family": "Georgia, serif" });
        text("This certifies that", 500, 168, 18, INK);
        text(window.CONFIG?.student || "Student", 500, 210, 36, INK, { "font-family": "Georgia, serif", "font-weight": "bold" });
        el("line", { x1: 280, y1: 238, x2: 720, y2: 238, stroke: gold, "stroke-width": 2 });
        text("completed all four skills of the practice test", 500, 265, 18, INK);
        ["listening", "reading", "writing", "speaking"].forEach((k, i) => {
            const x = 115 + i * 155;
            el("rect", { x, y: 300, width: 140, height: 100, rx: 8, fill: "#f3f6fc", stroke: blue });
            text(k[0].toUpperCase() + k.slice(1), x + 70, 325, 18, INK);
            text(band(a[k]), x + 70, 368, 36, blue, { "font-weight": "bold" });
        });
        el("rect", { x: 750, y: 300, width: 140, height: 100, rx: 8, fill: blue });
        text("Overall band", 820, 325, 18, "#ffffff");
        text(band(a.overall), 820, 368, 40, "#ffffff", { "font-weight": "bold" });
        text(`CEFR level (approximate): ${level}`, 500, 437, 20, INK);
        text(`Date: ${new Date().toLocaleDateString("en-GB")}`, 180, 505, 18, INK);
        text(`No. SA-${Date.now().toString(36).toUpperCase()}`, 820, 505, 18, INK);
        text("Practice estimate by SaiA Teacher. Not an official IELTS result.", 500, 552, 15, "#555555");

        const frame = el("foreignObject", { x: 320, y: 470, width: 360, height: 65 });
        const style = "font:18px sans-serif;padding:8px 24px;margin:0 6px";
        const print = html("button", "Print / PDF", style, frame);
        const save = html("button", "Download PNG", style, frame);
        const picture = () => {
            const copy = board.cloneNode(true);
            copy.querySelectorAll("foreignObject").forEach((node) => node.remove());
            copy.setAttribute("width", 1000);
            copy.setAttribute("height", 600);
            return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(copy));
        };
        print.onclick = () => {
            const page = window.open("", "_blank");
            if (!page) return;
            page.document.write("<title>SaiA certificate</title><style>@page{size:A4 landscape;margin:8mm}body{margin:0}img{width:100%}</style>");
            const img = page.document.createElement("img");
            img.onload = () => page.print();
            img.src = picture();
            page.document.body.appendChild(img);
        };
        save.onclick = () => {
            const image = new Image();
            image.onload = () => {
                const canvas = Object.assign(document.createElement("canvas"), { width: 2000, height: 1200 });
                canvas.getContext("2d").drawImage(image, 0, 0, 2000, 1200);
                Object.assign(document.createElement("a"),
                    { href: canvas.toDataURL("image/png"), download: "SaiA-certificate.png" }).click();
            };
            image.src = picture();
        };
    };
    FULL.push("ielts_reading", "ielts_listening", "ielts_writing", "ielts_speaking", "ielts_result", "ielts_certificate");

    // ---------- الرسم الحي: كل عنصر جديد يُرسم أمام الطالب ----------
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    const pen = document.createElementNS(NS, "circle");
    pen.setAttribute("r", 7);
    pen.setAttribute("fill", "#475569");

    function frames(duration, draw) {
        if (document.hidden) return Promise.resolve(draw(1));
        return new Promise((resolve) => {
            const start = performance.now();
            const timer = setInterval(() => {
                const k = Math.min(1, (performance.now() - start) / duration);
                draw(k * k * (3 - 2 * k));
                if (k === 1) { clearInterval(timer); resolve(); }
            }, 16);
        });
    }

    async function reveal(node, fast) {
        node.style.visibility = "";
        const tag = node.tagName;
        if (tag === "text") {
            const spans = [...node.querySelectorAll("tspan")].map((s) => [s, [...s.textContent]]);
            const total = spans.reduce((n, [, chars]) => n + chars.length, 0);
            await frames(Math.min(900, total * (fast ? 12 : 40)), (k) => {
                let left = Math.round(total * k);
                for (const [span, chars] of spans) {
                    span.textContent = chars.slice(0, Math.max(0, left)).join("");
                    left -= chars.length;
                }
            });
        } else if (tag === "image" || (tag === "circle") || node.getAttribute("fill") === "#ffffff" || node.getAttribute("fill") === "#e2e8f0") {
            await frames(fast ? 40 : 250, (k) => node.setAttribute("opacity", k));
        } else if (node.getTotalLength) {
            const length = node.getTotalLength();
            node.style.strokeDasharray = length;
            board.appendChild(pen);
            await frames(fast ? 35 : Math.min(800, 250 + length), (k) => {
                node.style.strokeDashoffset = length * (1 - k);
                const p = node.getPointAtLength(length * k);
                pen.setAttribute("cx", p.x);
                pen.setAttribute("cy", p.y);
            });
            node.style.strokeDasharray = node.style.strokeDashoffset = "";
            pen.remove();
        }
    }

    let queue = Promise.resolve();

    function loads(url) {
        return new Promise((resolve) => {
            const img = new Image();
            const done = (ok) => { clearTimeout(timer); resolve(ok); };
            const timer = setTimeout(() => done(false), 6000);
            img.onload = () => done(true);
            img.onerror = () => done(false);
            img.src = url;
        });
    }

    // الصفحة تفتح السبورة فقط إذا كان عليها شيء
    const announce = () => window.dispatchEvent(
        new CustomEvent("board-change", { detail: board.children.length > 0 })
    );

    async function perform(name, args) {
        if (name === "show_image" && !(await loads(String(args.url)))) return;
        if (FULL.includes(name)) board.replaceChildren();
        if (name !== "clear_board") window.dispatchEvent(new CustomEvent("board-change", { detail: true }));
        const before = board.children.length;
        TOOLS[name](args);
        const added = [...board.children].slice(before);
        added.forEach((node) => (node.style.visibility = "hidden"));
        announce();
        const fast = FULL.includes(name) || added.length > 8;
        for (const node of added) {
            await reveal(node, fast);
            if (!fast) await wait(60);
        }
    }

    window.runTool = (name, args) => {
        if (!Object.prototype.hasOwnProperty.call(TOOLS, name)) return false;
        const safe = args && typeof args === "object" ? args : {};
        queue = queue.then(() => perform(name, safe)).catch((error) => console.error(name, error));
        return true;
    };
})();
