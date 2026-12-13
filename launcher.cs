using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class Launcher
{
    [STAThread]
    private static void Main()
    {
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
