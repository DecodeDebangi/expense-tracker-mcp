# Security

This app stores personal financial records, so security problems matter even though it runs only on your own computer.

## Reporting a problem

Please report it privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Don't open a public issue for anything that could expose someone's data.

Useful details are what you found, how to reproduce it, and which version or commit you were using. Expect a reply within a week.

## What counts

- Anything that sends data off your computer, or lets another person or program read it
- Ways a crafted message to Claude could make the tools damage, delete or leak records
- Backups or exports being written somewhere other than the folders described in the README
- Settings files being changed beyond the app's own entry

## Built-in protections

- The app makes no network connections. A test blocks internet access and runs every tool, and CI runs it on every change.
- The app's code is checked so it can't import networking libraries.
- Database, backup and export files are created so only your user account can read them, on macOS and Linux.
