# Firefox

[Firefox](https://support.mozilla.org/products/firefox) for web pages, and for tools that sign in through a browser.

## Use it

Choose **Desktop apps** in the launch form, then **Yes** for **Install Firefox**. A notification says when it is ready.

It appears in the applications menu under **Internet**. Links from other programs open in it, so commands such as `gh auth login --web` and
`claude` can show their sign-in page.

- **A persistent profile** keeps bookmarks and sign-ins, in `~/.mozilla` or `~/.config/mozilla`. Everyone who can open that profile can use them.
- **The browser runs in the session**, so it sees the network of the server and not the one of your computer.

On Ubuntu it comes from Mozilla's own package archive at `ppa.launchpadcontent.net`, because Ubuntu's package needs snap. KasmOS gets Firefox ESR
from Debian. The browser is installed again each time.
