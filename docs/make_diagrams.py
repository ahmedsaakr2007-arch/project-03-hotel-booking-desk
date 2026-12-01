"""Regenerate the four diagrams of StayDesk.

    python docs/make_diagrams.py

Use case and data flow diagrams use Graphviz (`dot`); the activity (swimlanes)
and sequence diagrams use matplotlib. The rendered PNGs are already in docs/.
"""

from __future__ import annotations

import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE
FONT = "DejaVu Sans"

USE_CASE = f"""
digraph usecase {{
  rankdir=LR; splines=true; nodesep=0.35; ranksep=1.1; bgcolor="white";
  node [fontname="{FONT}", fontsize=11];
  edge [fontname="{FONT}", fontsize=9, color="#54657a"];

  receptionist [label="Receptionist", shape=box, style="rounded,filled",
                fillcolor="#e8f1fb", color="#2c3e50", width=1.4];
  guest [label="Guest", shape=box, style="rounded,filled",
         fillcolor="#e8f1fb", color="#2c3e50", width=1.4];
  manager [label="Manager", shape=box, style="rounded,filled",
           fillcolor="#e8f1fb", color="#2c3e50", width=1.4];

  subgraph cluster_sys {{
    label="StayDesk system"; style="rounded"; color="#2c3e50"; fontcolor="#2c3e50";
    fontsize=13; margin=18;
    uc_search [label="Search free rooms", shape=ellipse, style="dashed,filled", fillcolor="#ffffff"];
    uc_book   [label="Book room", shape=ellipse, style="dashed,filled", fillcolor="#ffffff"];
    uc_check  [label="Check overlap\\nand price", shape=ellipse, style="dashed,filled", fillcolor="#f7f7f7"];
    uc_cancel [label="Cancel reservation", shape=ellipse, style="dashed,filled", fillcolor="#ffffff"];
    uc_in     [label="Check in guest", shape=ellipse, style="dashed,filled", fillcolor="#ffffff"];
    uc_out    [label="Check out guest", shape=ellipse, style="dashed,filled", fillcolor="#ffffff"];
    uc_rooms  [label="Manage rooms\\nand rates", shape=ellipse, style="dashed,filled", fillcolor="#ffffff"];
    uc_report [label="View occupancy\\nreport", shape=ellipse, style="dashed,filled", fillcolor="#ffffff"];
  }}

  receptionist -> uc_search;
  receptionist -> uc_book;
  receptionist -> uc_cancel;
  receptionist -> uc_in;
  receptionist -> uc_out;
  guest -> uc_book;
  manager -> uc_rooms;
  manager -> uc_report;

  uc_search -> uc_check [style=dashed, arrowhead=vee, label="<<include>>"];
  uc_book   -> uc_check [style=dashed, arrowhead=vee, label="<<include>>"];
}}
"""

DFD = f"""
digraph dfd {{
  rankdir=LR; nodesep=0.45; ranksep=1.2; bgcolor="white";
  node [fontname="{FONT}", fontsize=10];
  edge [fontname="{FONT}", fontsize=8, color="#54657a"];

  e1 [label="E1 Receptionist", shape=box, style="filled", fillcolor="#e8f1fb", color="#2c3e50"];
  e2 [label="E2 Guest", shape=box, style="filled", fillcolor="#e8f1fb", color="#2c3e50"];
  e3 [label="E3 Manager", shape=box, style="filled", fillcolor="#e8f1fb", color="#2c3e50"];

  p1 [label="P1\\nSearch\\navailability", shape=circle, style="filled", fillcolor="#fff8e1", color="#b7791f", width=1.6];
  p2 [label="P2\\nMake\\nreservation", shape=circle, style="filled", fillcolor="#fff8e1", color="#b7791f", width=1.6];
  p3 [label="P3\\nCheck in /\\nout", shape=circle, style="filled", fillcolor="#fff8e1", color="#b7791f", width=1.5];
  p4 [label="P4\\nOccupancy\\nreport", shape=circle, style="filled", fillcolor="#fff8e1", color="#b7791f", width=1.5];

  d1 [label="D1 Rooms", shape=cylinder, style="filled", fillcolor="#eafaf1", color="#1e8449"];
  d2 [label="D2 Reservations", shape=cylinder, style="filled", fillcolor="#eafaf1", color="#1e8449"];
  d3 [label="D3 Guests", shape=cylinder, style="filled", fillcolor="#eafaf1", color="#1e8449"];

  {{rank=same; e1; e2; e3;}}
  {{rank=same; p1; p2; p3; p4;}}
  {{rank=same; d1; d2; d3;}}

  e1 -> p1 [label="dates, type"];
  e1 -> p2 [label="booking details"];
  e2 -> p3 [label="arrival / departure"];
  e3 -> p4 [label="report request"];
  p1 -> d1 [label="room status"];
  p1 -> d2 [label="booked dates", constraint=false];
  p2 -> d2 [label="new reservation"];
  p2 -> d3 [label="save guest"];
  p3 -> d2 [label="update stay", constraint=false];
  p3 -> d1 [label="room status", constraint=false];
  d2 -> p4 [label="stays", constraint=false];
  p4 -> e3 [label="occupancy report", constraint=false];
  p4 -> e1 [label="CSV report", constraint=false];
}}
"""


def render_dot(source: str, name: str) -> str:
    dot_path = os.path.join(OUT, f"{name}.dot")
    png_path = os.path.join(OUT, f"{name}.png")
    with open(dot_path, "w", encoding="utf-8") as fh:
        fh.write(source)
    subprocess.run(["dot", "-Tpng", "-Gdpi=120", dot_path, "-o", png_path], check=True)
    return png_path


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import (Circle, FancyArrowPatch, FancyBboxPatch,
                                    Polygon, Rectangle)
    return plt, Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle


def render_activity() -> str:
    plt, Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle = _plt()
    cols = {"ui": 2.0, "logic": 6.0, "data": 10.0}
    fig, ax = plt.subplots(figsize=(11, 8.8))
    ax.set_xlim(0, 12)
    ax.set_ylim(0.4, 12.4)
    ax.axis("off")

    for key, label, colour in (("ui", "Actor and UI tier", "#e8f1fb"),
                               ("logic", "Logic tier", "#fff8e1"),
                               ("data", "Data tier", "#eafaf1")):
        x = cols[key]
        ax.add_patch(Rectangle((x - 1.95, 0.8), 3.9, 10.6, facecolor=colour,
                               edgecolor="#2c3e50", alpha=0.35, zorder=0))
        ax.text(x, 11.65, label, ha="center", va="center", fontsize=11, color="#2c3e50")

    def box(x, y, text, fill="#ffffff", edge="#54657a", colour="#1b2631", w=3.0, h=0.62):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                    boxstyle="round,pad=0.06,rounding_size=0.12",
                                    facecolor=fill, edgecolor=edge, linewidth=1.1, zorder=2))
        ax.text(x, y, text, ha="center", va="center", fontsize=9, color=colour, zorder=3)

    def decision(x, y, text, w=2.3, h=1.0):
        ax.add_patch(Polygon([[x, y + h / 2], [x + w / 2, y], [x, y - h / 2],
                              [x - w / 2, y]], closed=True, facecolor="#fff8e1",
                             edgecolor="#b7791f", linewidth=1.1, zorder=2))
        ax.text(x, y, text, ha="center", va="center", fontsize=8.5, zorder=3)

    def arrow(p1, p2, text="", colour="#54657a", dashed=False, rad=0.0, tx=0.0, ty=0.12):
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11,
                                     color=colour, linewidth=1.1, zorder=1,
                                     linestyle="--" if dashed else "-",
                                     connectionstyle=f"arc3,rad={rad}"))
        if text:
            ax.text((p1[0] + p2[0]) / 2 + tx, (p1[1] + p2[1]) / 2 + ty, text,
                    fontsize=8, color=colour, ha="center")

    ui, logic, data = cols["ui"], cols["logic"], cols["data"]
    ax.add_patch(Circle((ui, 11.05), 0.16, facecolor="#2c3e50", edgecolor="#2c3e50", zorder=3))
    box(ui, 10.3, "Fill form: room, guest,\ncheck-in, check-out")
    box(ui, 9.4, "Click Book room")
    box(logic, 8.5, "Validate required\nfields and types")
    decision(logic, 7.5, "Input valid?")
    box(ui, 7.5, "Show error: missing\nor wrong input", fill="#fdecea",
        edge="#c0392b", colour="#c0392b")
    box(data, 6.5, "Query overlapping\nreservations")
    decision(logic, 5.5, "Room free for\nall nights?", w=2.4)
    box(ui, 5.5, "Show error: dates overlap\nanother booking", fill="#fdecea",
        edge="#c0392b", colour="#c0392b", w=3.4)
    box(logic, 4.5, "Calculate price\n(nights, weekend, discount)")
    box(data, 3.6, "INSERT reservation,\ncommit")
    box(ui, 2.8, "Show total and\nupdate the board")
    ax.add_patch(Circle((ui, 1.9), 0.2, facecolor="white", edgecolor="#2c3e50",
                        linewidth=2, zorder=3))
    ax.add_patch(Circle((ui, 1.9), 0.12, facecolor="#2c3e50", edgecolor="#2c3e50", zorder=3))

    arrow((ui, 10.89), (ui, 10.61))
    arrow((ui, 9.99), (ui, 9.71))
    arrow((ui + 0.3, 9.2), (logic - 0.4, 8.7), rad=-0.15)
    arrow((logic, 8.19), (logic, 8.0))
    arrow((logic - 1.15, 7.5), (ui + 1.5, 7.5), text="No")
    arrow((logic + 0.75, 7.25), (data - 1.2, 6.75), text="Yes", rad=-0.15, tx=0.3, ty=0.2)
    arrow((data, 6.19), (logic + 0.75, 5.75), rad=-0.15)
    arrow((logic - 1.2, 5.5), (ui + 1.7, 5.5), text="No")
    arrow((logic, 5.0), (logic, 4.81), text="Yes", tx=0.3, ty=0.0)
    arrow((logic + 0.6, 4.25), (data - 1.0, 3.8), rad=-0.15)
    arrow((data - 0.4, 3.3), (ui + 0.9, 2.95), rad=-0.15)
    arrow((ui, 2.49), (ui, 2.11))
    arrow((ui - 1.5, 7.2), (ui - 1.5, 2.1), dashed=True)
    arrow((ui - 1.5, 5.2), (ui - 1.5, 2.1), dashed=True)

    ax.text(0.2, 12.15, "StayDesk - booking a room (activity)", fontsize=13, color="#2c3e50")
    path = os.path.join(OUT, "02-activity-diagram.png")
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)
    return path


def render_sequence() -> str:
    plt, _, FancyArrowPatch, _, _, Rectangle = _plt()
    actors = ["User", "UI (web page)", "Service", "Database"]
    xs = [1, 4, 7, 10]

    fig, ax = plt.subplots(figsize=(11, 7.6))
    ax.set_xlim(0, 11.4)
    ax.set_ylim(0.4, 11.8)
    ax.axis("off")

    for x, name in zip(xs, actors):
        ax.add_patch(Rectangle((x - 0.85, 10.75), 1.7, 0.6, facecolor="#e8f1fb",
                               edgecolor="#2c3e50"))
        ax.text(x, 11.05, name, ha="center", va="center", fontsize=10)
        ax.plot([x, x], [1.0, 10.75], linestyle="--", color="#8899aa", linewidth=1)

    def msg(y, x1, x2, text, dashed=False, color="#2c3e50"):
        ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>", mutation_scale=12,
                                     color=color, linestyle="--" if dashed else "-",
                                     linewidth=1.2))
        ax.text((x1 + x2) / 2, y + 0.1, text, ha="center", va="bottom", fontsize=8.5,
                color=color)

    msg(10.2, xs[0], xs[1], "Fill form, click Book room")
    msg(9.6, xs[1], xs[2], "book(room, guest, start, end)")
    msg(9.0, xs[2], xs[2] + 0.9, "validate input", color="#7f8c8d")
    msg(8.4, xs[2], xs[3], "query overlapping reservations")
    msg(7.9, xs[3], xs[2], "rows found / none", dashed=True)

    ax.add_patch(Rectangle((0.35, 5.15), 10.4, 2.05, fill=False, linestyle="--",
                           edgecolor="#b7791f", linewidth=1.2))
    ax.text(0.45, 7.31, "alt  [rule broken: dates overlap another booking]",
            fontsize=8.5, color="#b7791f")
    msg(6.7, xs[2], xs[2] + 1.2, "raise ValidationError", color="#c0392b")
    msg(6.0, xs[2], xs[1], "gr.Error: Dates overlap another booking", dashed=True,
        color="#c0392b")
    msg(5.45, xs[1], xs[0], "red error toast", dashed=True, color="#c0392b")

    ax.add_patch(Rectangle((0.35, 1.0), 10.4, 3.85, fill=False, linestyle="--",
                           edgecolor="#1e8449", linewidth=1.2))
    ax.text(0.45, 4.95, "[rule ok]", fontsize=8.5, color="#1e8449")
    msg(4.4, xs[2], xs[3], "INSERT reservation, commit")
    msg(3.8, xs[3], xs[2], "row id", dashed=True)
    msg(3.1, xs[2], xs[1], "result object (nights, total)", dashed=True)
    msg(2.4, xs[1], xs[0], "gr.Info, total shown, board refreshed", dashed=True)

    ax.text(0.35, 11.5, "StayDesk - booking a room (sequence)", fontsize=13,
            color="#2c3e50")
    path = os.path.join(OUT, "03-sequence-diagram.png")
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)
    return path


if __name__ == "__main__":
    print(render_dot(USE_CASE, "01-use-case-diagram"))
    print(render_activity())
    print(render_sequence())
    print(render_dot(DFD, "04-data-flow-diagram"))
