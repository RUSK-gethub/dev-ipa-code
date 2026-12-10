using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class Program
{
    [STAThread]
    private static void Main()
    {
        string directory = AppDomain.CurrentDomain.BaseDirectory;
        string executable = Path.Combine(directory, "dsap.exe");

        if (!File.Exists(executable))
        {
            MessageBox.Show(
                "dsap.exe was not found next to this launcher.",
                "Dev ipa code",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error);
            return;
        }

        try
        {
            var startInfo = new ProcessStartInfo(executable, "gui")
            {
                WorkingDirectory = directory,
                UseShellExecute = false,
                CreateNoWindow = true,
            };
            using (Process process = Process.Start(startInfo))
            {
                if (process == null)
                {
                    MessageBox.Show(
                        "The Dev ipa code process could not be started.",
                        "Dev ipa code",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error);
                    return;
                }
                process.WaitForExit();
                if (process.ExitCode != 0)
                {
                    MessageBox.Show(
                        "The GUI exited with code " + process.ExitCode +
                        ". Run dsap.exe gui from a terminal for details.",
                        "Dev ipa code",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error);
                }
            }
        }
        catch (Exception error)
        {
            MessageBox.Show(
                error.Message,
                "Dev ipa code",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error);
        }
    }
}
