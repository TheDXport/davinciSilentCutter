import os

import config
from silence_detect import get_silence_intervals_sec, build_segments


def find_linked_items(timeline, item, file_path):
    other_type = "audio" if config.TRACK_TYPE == "video" else "video"
    start, end = item.GetStart(), item.GetEnd()
    linked = []

    track_count = timeline.GetTrackCount(other_type)
    for t in range(1, track_count + 1):
        for other in (timeline.GetItemListInTrack(other_type, t) or []):
            other_mp = other.GetMediaPoolItem()
            if not other_mp:
                continue
            if (other.GetStart() == start and other.GetEnd() == end
                    and other_mp.GetClipProperty("File Path") == file_path):
                linked.append({
                    "item": other,
                    "track_index": t,
                    "media_type": 2 if other_type == "audio" else 1,
                })
    return linked


def process_timeline(timeline, media_pool):
    items = list(timeline.GetItemListInTrack(config.TRACK_TYPE, config.TRACK_INDEX) or [])
    if not items:
        print(f"No clips found on {config.TRACK_TYPE} track {config.TRACK_INDEX}.")
        return

    processed, split_count = 0, 0

    for item in items:
        name = item.GetName()

        if config.SKIP_ALREADY_COLORED and item.GetClipColor() == config.SILENCE_CLIP_COLOR:
            print(f"Skipping '{name}' (already colored {config.SILENCE_CLIP_COLOR}).")
            continue

        mp_item = item.GetMediaPoolItem()
        if not mp_item:
            print(f"Skipping '{name}' (not a standard media clip — generator/title/compound?).")
            continue

        file_path = mp_item.GetClipProperty("File Path")
        if not file_path or not os.path.exists(file_path):
            print(f"Skipping '{name}' (no readable source file path).")
            continue

        fps_str = mp_item.GetClipProperty("FPS")
        try:
            fps = float(fps_str)
        except (TypeError, ValueError):
            fps = float(timeline.GetSetting("timelineFrameRate"))

        source_start = item.GetSourceStartFrame()
        source_end = item.GetSourceEndFrame()
        record_start = item.GetStart()

        print(f"Analyzing '{name}' ({file_path}) ...")
        silence_sec = get_silence_intervals_sec(file_path)
        silence_frames = [(round(s * fps), round(e * fps) - 1) for s, e in silence_sec]

        segments = build_segments(source_start, source_end, silence_frames)

        if len(segments) <= 1:
            print("  No silence found within used range — leaving as is.")
            processed += 1
            continue

        linked = find_linked_items(timeline, item, file_path)
        if linked:
            other_type = "audio" if config.TRACK_TYPE == "video" else "video"
            print(f"  Found {len(linked)} linked clip(s) on the {other_type} track "
                  f"— will delete/reinsert together.")

        items_to_delete = [item] + [l["item"] for l in linked]
        if not timeline.DeleteClips(items_to_delete, False):
            print(f"  WARNING: could not delete '{name}', skipping.")
            continue

        own_media_type = (2 if config.TRACK_TYPE == "audio" else 1) if linked else None
        group_size = 1 + len(linked)

        clip_infos = []
        cursor = record_start
        for seg in segments:
            duration = seg["end"] - seg["start"] + 1  # inclusive frame range

            primary = {
                "mediaPoolItem": mp_item,
                "startFrame": seg["start"],
                "endFrame": seg["end"],
                "trackIndex": config.TRACK_INDEX,
                "recordFrame": cursor,
            }
            if own_media_type is not None:
                primary["mediaType"] = own_media_type
            clip_infos.append(primary)

            for l in linked:
                clip_infos.append({
                    "mediaPoolItem": mp_item,
                    "startFrame": seg["start"],
                    "endFrame": seg["end"],
                    "trackIndex": l["track_index"],
                    "recordFrame": cursor,
                    "mediaType": l["media_type"],
                })

            cursor += duration

        new_items = media_pool.AppendToTimeline(clip_infos)
        expected_count = len(segments) * group_size
        if not new_items or len(new_items) != expected_count:
            print(f"  WARNING: re-insertion for '{name}' did not return the expected "
                  f"number of clips ({len(new_items) if new_items else 0}/{expected_count}). "
                  f"The original clip has already been removed — check the timeline and "
                  f"undo (Cmd/Ctrl+Z) in Resolve if needed.")
            continue

        colored, placement_failures = 0, 0
        for i, seg in enumerate(segments):
            group = new_items[i * group_size:(i + 1) * group_size]
            failed_in_group = [g for g in group if g is None]
            placement_failures += len(failed_in_group)
            if seg["is_silence"]:
                for g in group:
                    if g is not None:
                        g.SetClipColor(config.SILENCE_CLIP_COLOR)
                if not failed_in_group:
                    colored += 1

        if placement_failures:
            print(f"  WARNING: {placement_failures} piece(s) failed to place on the "
                  f"timeline (Resolve returned None) — check for a gap or overlap near "
                  f"'{name}' and undo (Cmd/Ctrl+Z) if needed.")

        split_count += 1
        processed += 1
        print(f"  Split into {len(segments)} segments ({colored} colored silent).")

    print(f"\nDone. {processed} clip(s) analyzed, {split_count} clip(s) split.")