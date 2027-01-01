using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Windows.Forms;

internal static class Launcher
{
    [STAThread]
    private static void Main(string[] args)
    {
        if (args.Length == 4 && args[0] == "--update")
        {
            ApplyUpdate(args);
            return;
        }

        string folder = AppDomain.CurrentDomain.BaseDirectory;
        string script = Path.Combine(folder, "cinenauta.py");
        if (!File.Exists(script))
        {
            ShowError("Mantenha o Cinenauta.exe na pasta que contém o arquivo cinenauta.py.");
            return;
        }

        string arguments = "\"" + script + "\"";
        string bundledPython = Path.Combine(folder, "runtime", "python", "pythonw.exe");
        if (File.Exists(bundledPython))
        {
            if (!Start(bundledPython, arguments, folder))
                ShowError("Não foi possível iniciar o Cinenauta. Execute o instalador novamente para reparar a instalação.");
            return;
        }

        string localPython = Path.Combine(folder, ".venv", "Scripts", "pythonw.exe");
        if ((File.Exists(localPython) && Start(localPython, arguments, folder))
            || Start("pythonw.exe", arguments, folder)
            || Start("pyw.exe", "-3 " + arguments, folder))
            return;

        ShowError("O Python para Windows não foi encontrado. Consulte o README para configurar o Cinenauta.");
    }

    // This copy runs outside the installation so Setup can replace the launcher and Python.
    private static void ApplyUpdate(string[] args)
    {
        string folder = args[2];
        string setup = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "setup.exe");
        try
        {
            using (Process parent = Process.GetProcessById(int.Parse(args[1])))
            {
                if (!parent.WaitForExit(60000))
                {
                    ShowError("O Cinenauta ainda está aberto. Feche o aplicativo e tente novamente.");
                    return;
                }
            }
        }
        catch (ArgumentException)
        {
            // The app already exited before the helper started.
        }

        bool installed = false;
        try
        {
            using (FileStream file = File.Open(setup, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (SHA256 hash = SHA256.Create())
            {
                string digest = BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "");
                if (String.Equals(digest, args[3], StringComparison.OrdinalIgnoreCase))
                {
                    string options = "/SP- /SILENT /SUPPRESSMSGBOXES /NORESTART /DIR=\"" + folder + "\"";
                    using (Process installer = Process.Start(new ProcessStartInfo(setup, options)
                    {
                        WorkingDirectory = AppDomain.CurrentDomain.BaseDirectory,
                        UseShellExecute = false
                    }))
                    {
                        installer.WaitForExit();
                        installed = installer.ExitCode == 0;
                    }
                }
            }
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        catch (Win32Exception) { }

        if (!installed)
            ShowError("Não foi possível concluir a atualização. Tente novamente em Configurações → Sobre.");
        if (!Start(Path.Combine(folder, "Cinenauta.exe"), "", folder))
            ShowError("Não foi possível reabrir o Cinenauta. Execute o instalador para reparar a instalação.");
    }

    private static bool Start(string executable, string arguments, string folder)
    {
        try
        {
            using (Process process = Process.Start(new ProcessStartInfo(executable, arguments)
            {
                WorkingDirectory = folder,
                UseShellExecute = false,
                CreateNoWindow = true
            }))
                return process != null;
        }
        catch (Win32Exception)
        {
            return false;
        }
    }

    private static void ShowError(string message)
    {
        MessageBox.Show(message, "Cinenauta", MessageBoxButtons.OK, MessageBoxIcon.Error);
    }
}
