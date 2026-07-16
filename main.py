from resolve_connect import connect_resolve, get_project_and_timeline
from silence_detect import check_ffmpeg
from timeline_processor import process_timeline


def main():
    check_ffmpeg()
    resolve = connect_resolve()
    project, timeline = get_project_and_timeline(resolve)
    media_pool = project.GetMediaPool()

    print(f"Project: {project.GetName()} | Timeline: {timeline.GetName()}")
    process_timeline(timeline, media_pool)


if __name__ == "__main__":
    main()
