"""Generate Google Flow movie.toml and I2V video plan from episode.json.

Usage:
  python pipeline/build_movie_toml.py episodes/S1_U1_EP01_magnet/episode.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def toml_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Flow movie.toml and I2V video plan from episode.json")
    parser.add_argument("episode_json", type=Path, help="Path to episode.json")
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"], help="Target video aspect ratio")
    parser.add_argument("--model", default="omni-1.2", help="Flow video model alias (omni-1.2 or veo-lite)")
    args = parser.parse_args()

    ep_path = args.episode_json.resolve()
    ep_dir = ep_path.parent
    root_dir = ep_dir.parent.parent

    episode = json.loads(ep_path.read_text(encoding="utf-8"))
    project_cfg = json.loads((root_dir / "docs" / "project_config.json").read_text(encoding="utf-8"))
    chars_cfg = json.loads((root_dir / "bible" / "characters" / "characters.json").read_text(encoding="utf-8"))

    video_dir = ep_dir / "video_out"
    video_dir.mkdir(parents=True, exist_ok=True)

    video_panels = [p for p in episode["panels"] if p.get("video_scene")]
    flow_project_id = project_cfg["flow"]["project_id"]

    lines: list[str] = [
        f"# Auto-generated Flow movie manifest for {episode['episode_id']} ({episode['title']})",
        "schema_version = 1",
        f'title = "{toml_escape(episode["episode_id"] + " - " + episode["title"])}"',
        f'project = "{flow_project_id}"',
        "",
        "[style]",
        'look = "High-budget 2D animated feature film (Studio Ghibli meets Makoto Shinkai sunlit atmosphere), refined 2D anime lineart, painterly gouache background"',
        'palette = "Warm golden afternoon sunlight with luminous cyan science effect ribbons"',
        'negative = "no text, no letters, no speech bubbles, no watermark, no 3D CGI, no plastic skin"',
        'suffix = "Smooth 2D feature anime motion, consistent character design, cinematic warm rim lighting."',
        "",
    ]

    ko_to_flow = {c["korean_name"]: c["flow_name"] for c in chars_cfg["characters"]}
    used_chars = {
        ko_to_flow[ch]
        for p in video_panels
        for ch in p.get("characters", [])
        if ch in ko_to_flow
    }

    for char in chars_cfg["characters"]:
        if char["flow_name"] not in used_chars:
            continue
        lines.extend(
            [
                "[[characters]]",
                f'name = "{char["flow_name"]}"',
                f'appearance = "{toml_escape(char["visual_signature"])}"',
                "",
            ]
        )

    i2v_scenes = []
    for idx, panel in enumerate(video_panels, start=1):
        pno = int(panel["panel_no"])
        scene_id = f"scene_{idx:02d}_panel_{pno:02d}"
        motion = panel.get("motion_prompt") or panel.get("image_prompt", "")
        duration = int(panel.get("video_duration", 6))
        scene_chars = [ko_to_flow[ch] for ch in panel.get("characters", []) if ch in ko_to_flow]
        narration = panel.get("narration_ko", "")

        lines.extend(
            [
                "[[scenes]]",
                f'id = "{scene_id}"',
                f'action = "{toml_escape(motion)}"',
                f'framing = "{toml_escape(panel.get("shot_type", "medium"))}"',
                f'aspect = "{args.aspect}"',
                f"duration = {duration}",
                f'model = "{args.model}"',
            ]
        )
        if scene_chars:
            quoted = ", ".join(f'"{c}"' for c in scene_chars)
            lines.append(f"characters = [{quoted}]")
        lines.append("")

        i2v_scenes.append(
            {
                "scene_id": scene_id,
                "panel_no": pno,
                "start_frame_image": str(ep_dir / "raw_panels" / f"panel_{pno:02d}.png"),
                "motion_prompt": motion,
                "narration_ko": narration,
                "duration": duration,
                "aspect": args.aspect,
                "model": args.model,
            }
        )

    movie_toml_path = video_dir / "movie.toml"
    movie_toml_path.write_text("\n".join(lines), encoding="utf-8")

    i2v_plan_path = video_dir / "i2v_plan.json"
    i2v_plan_path.write_text(
        json.dumps(
            {
                "episode_id": episode["episode_id"],
                "title": episode["title"],
                "flow_project_id": flow_project_id,
                "flow_profile": project_cfg["flow"]["profile"],
                "scenes": i2v_scenes,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Generated movie.toml ({len(video_panels)} scenes) -> {movie_toml_path}")
    print(f"Generated i2v_plan.json -> {i2v_plan_path}")


if __name__ == "__main__":
    main()
