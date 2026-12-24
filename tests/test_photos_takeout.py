import zipfile
from uhome_server.photos_takeout import scan

def test_scan_zip_plan_only(tmp_path):
    z = tmp_path / "takeout-001.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("Photos/big.mp4", b"x" * 2048)
        f.writestr("Photos/a.jpg", b"same")
        f.writestr("Photos/b.jpg", b"same")
        f.writestr("Photos/Screenshot_2024.png", b"shot")
    plan = scan([z], large_video_bytes=1024)
    assert plan["plan_only"] is True and plan["files"] == 4
    assert [v["name"] for v in plan["large_videos"]] == ["Photos/big.mp4"]
    assert len(plan["duplicate_groups"]) == 1
    assert plan["duplicates_reclaimable_bytes"] == 4
    assert len(plan["screenshots"]) == 1
    assert "60-day" in plan["delete_gate"]

def test_scan_dir(tmp_path):
    (tmp_path / "clip.mov").write_bytes(b"y" * 10)
    plan = scan([tmp_path], large_video_bytes=5)
    assert plan["large_videos_bytes"] == 10
