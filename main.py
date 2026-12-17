from __future__ import annotations


def main() -> None:
    try:
        from ui.app import CampusNavigationApp
        from ui.design import enable_high_dpi
    except ModuleNotFoundError as exc:
        raise SystemExit(
            f"Missing dependency: {exc.name}. See requirements.txt."
        ) from exc

    enable_high_dpi()
    CampusNavigationApp().mainloop()


if __name__ == "__main__":
    main()
