# PHP

[PHP](https://www.php.net/docs.php) on the command line, with [Composer](https://getcomposer.org/doc/) and the extensions that Laravel, Symfony
and WordPress tools ask for: cURL, GD, Intl, Mbstring, MySQL, PostgreSQL, SQLite, XML and Zip.

## Use it

Choose **Languages** in the launch form, then **Yes** for **Install PHP**. A notification says when it is ready.

```sh
composer create-project laravel/laravel my-app
cd my-app
php artisan serve
```

- **Open the page** at `http://localhost:8000` in the browser of the session. Pick [Firefox](../firefox/README.md) if it has none.
- **The version** is the one of the desktop, which `php --version` shows. For another one, use [mise](../mise/README.md) or a container.
- **Programs from `composer global require`** are in `~/.config/composer/vendor/bin`.

PHP comes from the package servers of Ubuntu or Debian and is installed again each time. Composer needs `repo.packagist.org` and `github.com`.
