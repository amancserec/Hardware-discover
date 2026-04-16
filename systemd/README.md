# systemd resource control deployment

## Units

- `hwdiscover-resource-control.service`: continuous rebalancing daemon
- `hwdiscover-resource-rebalance.service`: one-shot rebalance task
- `hwdiscover-resource-rebalance.path`: path-based trigger for hotplug/thermal/power updates

## Install

1. Copy unit files to `/etc/systemd/system/`.
2. Reload unit metadata: `systemctl daemon-reload`.
3. Enable daemon mode: `systemctl enable --now hwdiscover-resource-control.service`.
4. Enable trigger mode: `systemctl enable --now hwdiscover-resource-rebalance.path`.

## Notes

- By default, resource-control command runs in dry-run mode.
- To apply live properties, update ExecStart with `--apply --no-dry-run`.
- Ensure the `hwdiscover` executable path matches your install location.
