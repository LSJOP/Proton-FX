"""Steam title settings owned by Proton-FX Compatible."""
from pathlib import PurePosixPath

HD2 = "553850"
HD2_ENTRY_POINTS = {"start_protected_game.exe", "helldivers2.exe"}


def launch_arguments(app_id, arguments):
    # Steam also invokes Proton for install scripts using the title's AppID.
    if (app_id == HD2 and len(arguments) > 1
            and arguments[0] in {"run", "waitforexitandrun"}
            and PurePosixPath(arguments[1].replace("\\", "/")).name.lower() in HD2_ENTRY_POINTS
            and "--use-d3d11" not in arguments[2:]):
        return [*arguments, "--use-d3d11"]
    return arguments
