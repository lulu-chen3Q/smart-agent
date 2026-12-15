using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;

// Tiny native launcher: <name>.exe runs <name>.bat located next to it.
internal static class Launcher
{
    private static int Main()
    {
        string exePath = Assembly.GetExecutingAssembly().Location;
        string dir = Path.GetDirectoryName(exePath);
        string name = Path.GetFileNameWithoutExtension(exePath);
        string batPath = Path.Combine(dir, name + ".bat");

        if (!File.Exists(batPath))
        {
            Console.Error.WriteLine("[launcher] Script not found: " + batPath);
            Console.Error.WriteLine("Press any key to exit...");
            try { Console.ReadKey(true); } catch { }
            return 1;
        }

        var psi = new ProcessStartInfo
        {
            FileName = "cmd.exe",
            Arguments = "/c \"" + name + ".bat\"",
            WorkingDirectory = dir,
            UseShellExecute = false
        };

        try
        {
            using (var proc = Process.Start(psi))
            {
                proc.WaitForExit();
                return proc.ExitCode;
            }
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("[launcher] Failed to run " + batPath + ": " + ex.Message);
            try { Console.ReadKey(true); } catch { }
            return 1;
        }
    }
}
