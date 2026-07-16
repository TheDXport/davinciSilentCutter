import sys


def connect_resolve():
    try:
        import DaVinciResolveScript as dvr_script
    except ImportError:
        sys.exit(
            "Could not import DaVinciResolveScript.\n"
        )
    resolve = dvr_script.scriptapp("Resolve")
    if not resolve:
        sys.exit("Davinci is not running/Are you on free version of davinci?")
    return resolve


def get_project_and_timeline(resolve):
    project = resolve.GetProjectManager().GetCurrentProject()
    if not project:
        sys.exit("No project is currently open in Resolve")
    timeline = project.GetCurrentTimeline()
    if not timeline:
        sys.exit("No timeline is currently open.")
    return project, timeline
