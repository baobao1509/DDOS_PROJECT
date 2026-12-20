// Technical regression test only: no live packets or model metrics.
import cic.cs.unb.ca.jnetpcap.*;
import cic.cs.unb.ca.jnetpcap.worker.TrafficFlowWorker;
import java.nio.file.*;
import java.util.*;

public class CompletedFlowExportCheck {
    public static void main(String[] args) throws Exception {
        Path directory = Files.createTempDirectory("cfm-completed-test-");
        System.setProperty("java.io.tmpdir", directory.toString());
        TrafficFlowWorker worker = new TrafficFlowWorker("unused-test-interface");
        FlowGenerator generator = new FlowGenerator(true, 120000000L, 5000000L);
        final String[] expected = {null};
        generator.addFlowListener(flow -> {
            expected[0] = flow.dumpFlowBasedFeaturesEx();
            worker.onFlowGenerated(flow);
        });
        IdGenerator ids = new IdGenerator();
        byte[] src = {(byte)172,24,0,4}, dst = {(byte)172,24,0,3};
        long start = 1700000000000000L; // unit fixture; never a live measurement
        for (int i = 0; i < 3; i++) {
            BasicPacketInfo packet = new BasicPacketInfo(src, dst, 45000, 9090, 6, start + i * 1000, ids);
            packet.setHeaderBytes(20);
            packet.setPayloadBytes(i == 1 ? 19 : 0);
            if (i == 0) packet.setFlagSYN(true);
            if (i == 2) packet.setFlagRST(true);
            generator.addPacket(packet);
        }
        Path csv = directory.resolve("cic_live_current_flows.csv");
        List<String> lines = Files.readAllLines(csv);
        if (lines.size() != 2 || !lines.get(0).equals(FlowFeature.getHeader())
                || !lines.get(1).equals(expected[0])) {
            throw new AssertionError("Completed flow missing or feature vector changed: " + lines);
        }
        // Existing snapshot appends must preserve exactly one header.
        generator.dumpLabeledCurrentFlow(csv.toString(), FlowFeature.getHeader());
        if (Files.readAllLines(csv).size() != 2) throw new AssertionError("Completed flow exported again");
        System.out.println("PASS: short completed flow exported without snapshot; original feature vector retained; one header");
    }
}
