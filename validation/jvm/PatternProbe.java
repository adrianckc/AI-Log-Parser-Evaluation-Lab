import java.io.*;
import java.nio.charset.StandardCharsets;
import java.time.*;
import java.time.format.*;
import java.util.*;
import java.util.regex.*;

/** Private worker for run.py. Input is restricted to the runner's pinned synthetic matrix. */
public final class PatternProbe {
    static final DateTimeFormatter UTC = DateTimeFormatter
        .ofPattern("uuuu-MM-dd'T'HH:mm:ss'Z'", Locale.ROOT)
        .withResolverStyle(ResolverStyle.STRICT);
    static String decode(String s) {
        return new String(Base64.getDecoder().decode(s), StandardCharsets.UTF_8);
    }
    static String encode(String s) {
        return Base64.getEncoder().encodeToString(s.getBytes(StandardCharsets.UTF_8));
    }
    static boolean ip(String s) {
        String[] octets = s.split("\\.", -1);
        if (octets.length != 4) return false;
        for (String o : octets)
            if (o.isEmpty() || (o.length() > 1 && o.startsWith("0")) || Integer.parseInt(o) > 255)
                return false;
        return true;
    }
    // Additional post-match code for this experiment only. No host lookups.
    static Object[] validate(String kind, String line, String[] g) {
        if (line.isEmpty() || line.length() > 1024 || line.chars().anyMatch(c -> c < 32 || c > 126))
            return null;
        switch (kind) {
            case "AUTH": case "HOSTILE":
                if (!ip(g[0]) || !Set.of("ALLOW","DENY").contains(g[2])) return null;
                return new Object[]{g[0],g[1],g[2]};
            case "PROXY":
                try {
                    if (LocalDateTime.parse(g[0], UTC).getYear() < 1) return null;
                } catch (DateTimeParseException invalid) { return null; }
                if (!ip(g[1]) || !Set.of("PERMIT","BLOCK").contains(g[2])) return null;
                if (g[3].length() > 1 && g[3].startsWith("0")) return null;
                long n = Long.parseLong(g[3]);
                if (n > Integer.MAX_VALUE) return null;
                return new Object[]{g[0],g[1],g[2],(int)n};
            case "DNS":
                if (!ip(g[2]) || !Set.of("NOERROR","NXDOMAIN").contains(g[1])) return null;
                for (String label : g[0].split("\\.", -1)) {
                    // The lexical expression already restricts label characters.
                    if (label.isEmpty() || label.length() > 63 || label.startsWith("-") || label.endsWith("-"))
                        return null;
                }
                return new Object[]{g[0].toLowerCase(Locale.ROOT),g[1],g[2]};
            default: throw new IllegalArgumentException("unknown case");
        }
    }
    public static void main(String[] args) throws Exception {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.US_ASCII));
        PrintWriter out = new PrintWriter(new OutputStreamWriter(System.out, StandardCharsets.US_ASCII));
        out.println("JVM\t"+encode(System.getProperty("java.runtime.version"))+"\t"+encode(System.getProperty("java.vm.name")));
        String record, kind = null;
        Pattern pattern = null;
        while ((record = in.readLine()) != null) {
            String[] f = record.split("\t",-1);
            if (f.length != 3) throw new IOException("bad frame");
            if ("P".equals(f[0])) {
                kind = f[1];
                pattern = Pattern.compile(decode(f[2]));
                out.println("P\t"+kind+"\t"+pattern.matcher("").groupCount());
                continue;
            }
            if (!"R".equals(f[0]) || pattern == null) throw new IOException("missing draft");
            String line = decode(f[2]);
            Matcher m = pattern.matcher(line);
            boolean match = m.matches();
            if (pattern.matcher(line).find() != match) throw new IOException("anchor mismatch: "+f[1]);
            if (!match) {
                out.println("R\t"+f[1]+"\tN");
                continue;
            }
            String[] g = new String[m.groupCount()];
            for (int i=0; i<g.length; i++) g[i] = m.group(i+1);
            Object[] parsed = validate(kind, line, g);
            StringJoiner fields = new StringJoiner("\t");
            fields.add("R").add(f[1]).add(parsed==null ? "L" : "A");
            for (String s:g) fields.add(encode(s));
            if (parsed!=null) for (Object v:parsed)
                fields.add(v instanceof Integer ? "I"+v : "S"+encode((String)v));
            out.println(fields);
        }
        out.flush();
        if (out.checkError()) throw new IOException("incomplete response");
    }
}
