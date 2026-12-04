import java.awt.Graphics2D;
import java.awt.Point;
import java.awt.image.BufferedImage;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.logging.Level;
import java.util.logging.Logger;
import javax.imageio.ImageIO;

import jpsxdec.formats.RgbIntImage;
import jpsxdec.psxvideo.bitstreams.BitStreamAnalysis;
import jpsxdec.psxvideo.bitstreams.BitStreamCompressor;
import jpsxdec.psxvideo.bitstreams.BitStreamUncompressor_STRv2;
import jpsxdec.psxvideo.encode.MdecEncoder;
import jpsxdec.psxvideo.encode.MacroBlockEncoder;
import jpsxdec.psxvideo.encode.PsxYCbCrImage;
import jpsxdec.psxvideo.mdec.Ac0Checker;
import jpsxdec.psxvideo.mdec.MdecDecoder_double;
import jpsxdec.psxvideo.mdec.MdecException;
import jpsxdec.psxvideo.mdec.ParsedMdecImage;
import jpsxdec.psxvideo.mdec.idct.PsxMdecIDCT_double;

/** Burn transparent overlay PNGs into RGB macroblocks of retail STRv2 frames. */
public class MovieOverlay {
    private static final int WIDTH = 320;
    private static final int HEIGHT = 240;
    private static final int SECTOR = 2352;
    private static final int HEADER = 24;
    private static final int CHUNK = 2016;
    private static final int CHUNK_START = HEADER + 32;
    private static final int STR_MAGIC = 0x80010160;

    private static class Overlay {
        final BufferedImage pixels;
        final List<Point> macroblocks = new ArrayList<>();

        Overlay(Path path) throws Exception {
            pixels = ImageIO.read(path.toFile());
            if (pixels == null || pixels.getWidth() != WIDTH || pixels.getHeight() != HEIGHT
                    || !pixels.getColorModel().hasAlpha()) {
                throw new IllegalArgumentException("Invalid transparent movie overlay " + path);
            }
            boolean[][] touched = new boolean[WIDTH / 16][HEIGHT / 16];
            for (int y = 0; y < HEIGHT; y++) {
                for (int x = 0; x < WIDTH; x++) {
                    if ((pixels.getRGB(x, y) >>> 24) != 0 && !touched[x / 16][y / 16]) {
                        touched[x / 16][y / 16] = true;
                        macroblocks.add(new Point(x / 16, y / 16));
                    }
                }
            }
            if (macroblocks.isEmpty()) {
                throw new IllegalArgumentException("Empty movie overlay " + path);
            }
        }
    }

    private static Overlay[] readPlan(Path plan, int frameCount) throws Exception {
        Overlay[] overlays = new Overlay[frameCount + 1];
        for (String row : Files.readAllLines(plan)) {
            String[] columns = row.split("\\t", 3);
            int first = Integer.parseInt(columns[0]);
            int last = Integer.parseInt(columns[1]);
            if (first < 1 || last < first || last > frameCount) {
                throw new IllegalArgumentException("Invalid frame interval " + row);
            }
            Overlay overlay = new Overlay(plan.resolveSibling(columns[2]));
            for (int frame = first; frame <= last; frame++) {
                if (overlays[frame] != null) {
                    throw new IllegalArgumentException("Overlapping overlays at frame " + frame);
                }
                overlays[frame] = overlay;
            }
        }
        return overlays;
    }

    private static List<List<Integer>> scanFrames(ByteBuffer disc) {
        if (disc.capacity() % SECTOR != 0) {
            throw new IllegalArgumentException("Incomplete raw movie sector");
        }
        List<List<Integer>> frames = new ArrayList<>();
        frames.add(null); // Retail frame numbers start at 1.
        List<Integer> chunks = null;
        for (int sector = 0; sector < disc.capacity(); sector += SECTOR) {
            int header = sector + HEADER;
            if (disc.getInt(header) != STR_MAGIC || (disc.get(sector + 18) & 0x4E) != 0x48) {
                continue;
            }
            int index = disc.getShort(header + 4);
            int count = disc.getShort(header + 6);
            int frame = disc.getInt(header + 8);
            if (disc.getShort(header + 16) != WIDTH || disc.getShort(header + 18) != HEIGHT
                    || disc.getShort(header + 26) != 2 || count < 1 || count > 10
                    || disc.getInt(header + 12) < 8 || disc.getInt(header + 12) > count * CHUNK) {
                throw new IllegalArgumentException("Unexpected STR header at sector " + sector / SECTOR);
            }
            if (index == 0) {
                if (frame != frames.size()) {
                    throw new IllegalArgumentException("Unexpected frame number " + frame);
                }
                chunks = new ArrayList<>(count);
                frames.add(chunks);
            }
            if (chunks == null || frame != frames.size() - 1 || index != chunks.size()) {
                throw new IllegalArgumentException("Out-of-order chunk in frame " + frame);
            }
            chunks.add(sector);
        }
        for (int frame = 1; frame < frames.size(); frame++) {
            List<Integer> locations = frames.get(frame);
            for (int offset : locations) {
                if (locations.size() != disc.getShort(offset + HEADER + 6)) {
                    throw new IllegalArgumentException("Incomplete frame " + frame);
                }
            }
        }
        return frames;
    }

    private static byte[] compress(BitStreamCompressor compressor, MdecEncoder encoder,
                                   int sourceScale, int maxScale, int capacity, int limit) throws Exception {
        int[] proposed = new int[6];
        for (int qscale = sourceScale; qscale <= maxScale; qscale++) {
            Arrays.fill(proposed, qscale);
            for (MacroBlockEncoder block : encoder) {
                block.setToFullEncode(proposed);
            }
            try {
                byte[] bytes = compressor.compress(encoder.getStream());
                int mdecHalf = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).getShort();
                if (bytes.length <= capacity && mdecHalf <= limit) {
                    return bytes;
                }
            } catch (MdecException.TooMuchEnergy ex) {
                // A coarser quantizer may fit the existing bits and coefficient budget.
            }
        }
        return null;
    }

    private static boolean patchFrame(ByteBuffer disc, List<Integer> locations, Overlay overlay,
                                      MdecDecoder_double decoder, int limit, String id) throws Exception {
        byte[] bytes = new byte[locations.size() * CHUNK];
        for (int chunk = 0; chunk < locations.size(); chunk++) {
            System.arraycopy(disc.array(), locations.get(chunk) + CHUNK_START, bytes, chunk * CHUNK, CHUNK);
        }
        BitStreamUncompressor_STRv2 source = BitStreamUncompressor_STRv2.makeV2(bytes);
        ParsedMdecImage parsed = new ParsedMdecImage(Ac0Checker.wrapWithChecker(source, true), WIDTH, HEIGHT);
        BitStreamCompressor compressor = source.makeCompressor();
        decoder.decode(parsed.getStream());
        RgbIntImage rgb = new RgbIntImage(WIDTH, HEIGHT);
        decoder.readDecodedRgb(WIDTH, HEIGHT, rgb.getData(), 0, WIDTH);
        BufferedImage image = rgb.toBufferedImage();
        Graphics2D paint = image.createGraphics();
        paint.drawImage(overlay.pixels, 0, 0, null);
        paint.dispose();

        PsxYCbCrImage yuv = new PsxYCbCrImage(image);
        MdecEncoder encoder = new MdecEncoder(parsed, yuv, overlay.macroblocks);
        int originalScale = source.getQuantizationScale();
        // Requantizing only the text blocks can leave visible rectangular differences.
        // Try the original quantizer for those blocks before recompressing the whole frame.
        byte[] replacement = compress(compressor, encoder, originalScale, originalScale, bytes.length, limit);
        boolean full = replacement == null;
        if (full) {
            encoder = new MdecEncoder(yuv, WIDTH, HEIGHT);
            replacement = compress(compressor, encoder, originalScale, 63, bytes.length, limit);
        }
        if (replacement == null) {
            throw new IllegalStateException("Subtitle does not fit frame " + id);
        }
        BitStreamAnalysis analysis = new BitStreamAnalysis(replacement, WIDTH, HEIGHT);
        int used = analysis.calculateUsedBytesRoundUp4();
        if (!analysis.hasCorrectPaddingBits() || used > bytes.length
                || analysis.calculateMdecHalfCeiling32() > limit) {
            throw new IllegalStateException("Invalid replacement frame " + id + ": bytes " + used
                    + "/" + bytes.length + ", MDEC " + analysis.calculateMdecHalfCeiling32()
                    + "/" + limit + ", padding " + analysis.hasCorrectPaddingBits());
        }
        byte[] padded = new byte[bytes.length];
        System.arraycopy(replacement, 0, padded, 0, Math.min(replacement.length, used));
        ByteBuffer bsHeader = ByteBuffer.wrap(replacement).order(ByteOrder.LITTLE_ENDIAN);
        for (int chunk = 0; chunk < locations.size(); chunk++) {
            int sector = locations.get(chunk);
            int header = sector + HEADER;
            disc.putInt(header + 12, used);
            disc.putShort(header + 20, analysis.calculateMdecHalfCeiling32());
            disc.putShort(header + 24, bsHeader.getShort(4));
            System.arraycopy(padded, chunk * CHUNK, disc.array(), sector + CHUNK_START, CHUNK);
        }
        return full;
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 3) {
            throw new IllegalArgumentException("MovieOverlay retail.mov plan.tsv patched.mov");
        }
        Logger.getLogger("").setLevel(Level.SEVERE);
        Path source = Paths.get(args[0]);
        ByteBuffer disc = ByteBuffer.wrap(Files.readAllBytes(source)).order(ByteOrder.LITTLE_ENDIAN);
        List<List<Integer>> frames = scanFrames(disc);
        Overlay[] overlays = readPlan(Paths.get(args[1]), frames.size() - 1);
        int limit = frames.subList(1, frames.size()).stream()
                .mapToInt(chunks -> disc.getShort(chunks.get(0) + HEADER + 20)).max().getAsInt();

        MdecDecoder_double decoder = new MdecDecoder_double(new PsxMdecIDCT_double(), WIDTH, HEIGHT);
        int modified = 0;
        int recompressed = 0;
        for (int frame = 1; frame < overlays.length; frame++) {
            if (overlays[frame] == null) {
                continue;
            }
            if (patchFrame(disc, frames.get(frame), overlays[frame], decoder, limit, source.getFileName() + "/" + frame)) {
                recompressed++;
            }
            modified++;
        }
        Files.write(Paths.get(args[2]), disc.array());
        System.out.printf("%d %d %d%n", frames.size() - 1, modified, recompressed);
    }
}
