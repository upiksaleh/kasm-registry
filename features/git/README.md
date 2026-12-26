# Git identity

The name and email address that Git writes in your commits.

## Use it

Fill in **Git name** and **Git email** in the launch form. They apply to every repository in the session.

```sh
git config user.name
```

They are only defaults. A name or address in your profile (`git config --global`) or in a repository wins.

## For administrators

Leave both fields blank on the **New** page, unless all users share one identity. What you enter there is public if you publish the
registry.
