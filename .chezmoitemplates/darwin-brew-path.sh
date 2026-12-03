ensure_brew_on_path() {
    if command -v brew >/dev/null 2>&1; then
        return
    fi

    local prefix
    for prefix in /opt/workbrew "${HOMEBREW_PREFIX:-}" /opt/homebrew /usr/local; do
        if [ -n "$prefix" ] && [ -x "$prefix/bin/brew" ]; then
            export PATH="$prefix/bin:$PATH"
            return
        fi
    done
}
