import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.regex.Pattern;

/** Internal worker. The caller sends only regenerated, pinned drafts and synthetic lines. */
public final class RegexTiming {
    static String decode(String s) {
        return new String(Base64.getDecoder().decode(s), StandardCharsets.UTF_8);
    }
    static long batch(Pattern pattern, String line, boolean positive) {
        long start = System.nanoTime();
        int count = 0;
        for (int i = 0; i < 1000; i++) {
            if (pattern.matcher(line).matches()) count++;
        }
        long elapsed = System.nanoTime() - start;
        if (count != (positive ? 1000 : 0)) throw new AssertionError("unexpected lexical result");
        return elapsed;
    }
    public static void main(String[] args) throws IOException {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.US_ASCII));
        // Exercise both result paths for each grammar before collecting samples.
        java.util.List<String> frames = in.lines().toList();
        for (String warm : frames) {
            String[] f = warm.split("\t", -1);
            if (f[0].endsWith("-valid") || f[0].endsWith("-length-1024")) {
                Pattern p = Pattern.compile(decode(f[1]));
                String text = decode(f[2]);
                for (int i = 0; i < 30; i++) batch(p, text, f[3].equals("1"));
            }
        }
        for (String frame : frames) {
            String[] parts = frame.split("\t", -1);
            if (parts.length != 4) throw new IOException("bad timing frame");
            Pattern pattern = Pattern.compile(decode(parts[1]));
            String line = decode(parts[2]);
            boolean positive = parts[3].equals("1");
            for (int i = 0; i < 5; i++) batch(pattern, line, positive);
            long[] samples = new long[21];
            for (int i = 0; i < samples.length; i++) samples[i] = batch(pattern, line, positive);
            Arrays.sort(samples);
            System.out.println(parts[0] + "\t" + samples[10] + "\t" + samples[19]);
        }
    }
}
