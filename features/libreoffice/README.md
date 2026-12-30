# LibreOffice

[LibreOffice](https://www.libreoffice.org/), for documents, spreadsheets and presentations.

## Use it

Choose **Desktop apps** in the launch form, then **Yes** for **Install LibreOffice**. A notification says when it is ready.

It appears in the applications menu under **Office**.

Writer, Calc and Impress open Word, Excel and PowerPoint files as well. Convert a file without opening a window:

```sh
soffice --headless --convert-to pdf report.docx
```

Files that you want to keep belong in a persistent profile or in **Downloads**, if Kasm lets you download files.

This is the largest one, about 400 MB, so it can take a few minutes on a slow connection.

It comes from the package servers of Ubuntu or Debian and is installed again each time.
