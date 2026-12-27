using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;

// Per-process SDL hint for the original Steam command. No persistent settings.
internal static class Sessao
{
    private static string Quote(string value)
    {
        var result = new StringBuilder("\"");
        int slashes = 0;
        foreach (char current in value)
        {
            if (current == '\\')
            {
                slashes++;
                continue;
            }
            result.Append('\\', current == '"' ? slashes * 2 + 1 : slashes);
            slashes = 0;
            result.Append(current);
        }
        return result.Append('\\', slashes * 2).Append('"').ToString();
    }

    public static int Main(string[] args)
    {
        string here = AppDomain.CurrentDomain.BaseDirectory;
        string game = Path.GetFullPath(Path.Combine(here, @"..\PlagueProject.exe"));
        if (args.Length < 1 || !File.Exists(game) ||
            !String.Equals(Path.GetFullPath(args[0]), game, StringComparison.OrdinalIgnoreCase) ||
            String.IsNullOrEmpty(Environment.GetEnvironmentVariable("SteamAppId")))
        {
            Console.Error.WriteLine("Launch Thymesia from Steam using the original command.");
            return 2;
        }
        var start = new ProcessStartInfo(game, String.Join(" ", args.Skip(1).Select(Quote).ToArray()));
        start.WorkingDirectory = Path.GetDirectoryName(game);
        start.UseShellExecute = false;
        start.EnvironmentVariables["SDL_JOYSTICK_HIDAPI_PS4_RUMBLE"] = "1";
        using (var child = Process.Start(start))
        {
            child.WaitForExit();
            return child.ExitCode;
        }
    }
}
