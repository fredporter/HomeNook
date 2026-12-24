# Google Photos Takeout reclaim

Photos is ~277-297GB of the hello@agentdigital.com.au quota, no
full-library API (rclone/Photos API only sees app-uploaded media).
Takeout is the only route. Setup Story: MarkSmith `photos-takeout`
(wizard, Dell) — takeout.google.com, deselect all, Photos only,
export to Drive/download, .zip, 50GB parts, tell Agent Digital.

Scan on Dell (plan only, never deletes):

    PYTHONPATH=~/Code/HomeNook/src ~/Code/MarkSmith/backend/.venv/bin/python \
      -m uhome_server.photos_takeout takeout-*.zip

Reports large videos (>=100MB), exact duplicates (sha256),
screenshots. Archive copy hash-verified on Dell first; Fred deletes
per tranche in the Photos UI (60-day trash, recoverable).
