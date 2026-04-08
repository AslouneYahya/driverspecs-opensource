package com.driverspecs.service;

import com.driverspecs.config.AffiliateConfig;
import jakarta.annotation.PostConstruct;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.stream.Collectors;

/**
 * Loads the wiper-data.csv at startup and exposes lookup methods.
 *
 * All data is held in memory using HashMaps for sub-millisecond lookups.
 * The dataset is read-only so there's no need for a database.
 */
@Service
public class WiperDataService {

    private final AffiliateConfig affiliateConfig;

    // Car logos self-hosted in /static/img/logos/
    private static final String LOGO_BASE_URL = "/img/logos/";

    private static final Map<String, String> MAKE_LOGO_SLUGS = Map.ofEntries(
            Map.entry("acura", "acura"),
            Map.entry("alfa romeo", "alfa-romeo"),
            Map.entry("audi", "audi"),
            Map.entry("bmw", "bmw"),
            Map.entry("buick", "buick"),
            Map.entry("cadillac", "cadillac"),
            Map.entry("chevrolet", "chevrolet"),
            Map.entry("chrysler", "chrysler"),
            Map.entry("dodge", "dodge"),
            Map.entry("fiat", "fiat"),
            Map.entry("ford", "ford"),
            Map.entry("genesis", "genesis"),
            Map.entry("gmc", "gmc"),
            Map.entry("honda", "honda"),
            Map.entry("hyundai", "hyundai"),
            Map.entry("infiniti", "infiniti"),
            Map.entry("jaguar", "jaguar"),
            Map.entry("jeep", "jeep"),
            Map.entry("kia", "kia"),
            Map.entry("land rover", "land-rover"),
            Map.entry("lexus", "lexus"),
            Map.entry("lincoln", "lincoln"),
            Map.entry("maserati", "maserati"),
            Map.entry("mazda", "mazda"),
            Map.entry("mercedes", "mercedes-benz"),
            Map.entry("mini", "mini"),
            Map.entry("mitsubishi", "mitsubishi"),
            Map.entry("nissan", "nissan"),
            Map.entry("porsche", "porsche"),
            Map.entry("ram", "ram"),
            Map.entry("subaru", "subaru"),
            Map.entry("tesla", "tesla"),
            Map.entry("toyota", "toyota"),
            Map.entry("volkswagen", "volkswagen"),
            Map.entry("volvo", "volvo")
    );

    private final List<WiperRecord> allRecords = new ArrayList<>();
    private final Map<String, WiperRecord> bySlug = new LinkedHashMap<>();
    private final Map<String, List<WiperRecord>> byMake = new LinkedHashMap<>();
    private final Map<String, List<WiperRecord>> byMakeModel = new LinkedHashMap<>();
    private final List<String> allMakes = new ArrayList<>();

    public WiperDataService(AffiliateConfig affiliateConfig) {
        this.affiliateConfig = affiliateConfig;
    }

    @PostConstruct
    public void loadData() {
        try {
            var resource = new ClassPathResource("data/wiper-data.csv");
            try (var reader = new BufferedReader(
                    new InputStreamReader(resource.getInputStream(), StandardCharsets.UTF_8))) {

                reader.readLine(); // skip header
                String line;
                while ((line = reader.readLine()) != null) {
                    String[] parts = parseCsvLine(line);
                    if (parts.length < 9) continue;

                    WiperRecord rec = new WiperRecord();
                    rec.year          = parts[0].trim();
                    rec.make          = parts[1].trim();
                    rec.model         = parts[2].trim();
                    rec.driverSize    = parts[3].trim();
                    rec.passengerSize = parts[4].trim();
                    rec.rearSize      = parts[5].trim();
                    rec.connectorType = parts[6].trim();
                    rec.notes         = parts[7].trim();
                    rec.urlSlug       = parts[8].trim();

                    if (!rec.urlSlug.startsWith("/wiper-size/")) {
                        rec.urlSlug = "/wiper-size/" + rec.urlSlug.replaceFirst("^/wiper-size/", "")
                                .replaceFirst("^/", "");
                    }

                    allRecords.add(rec);
                    bySlug.put(rec.urlSlug, rec);

                    String makeKey = rec.make.toLowerCase().replace(" ", "-");
                    byMake.computeIfAbsent(makeKey, k -> new ArrayList<>()).add(rec);

                    String makeModelKey = makeKey + "|" + rec.model.toLowerCase().replace(" ", "-");
                    byMakeModel.computeIfAbsent(makeModelKey, k -> new ArrayList<>()).add(rec);
                }
            }

            Set<String> makeSet = new TreeSet<>(String.CASE_INSENSITIVE_ORDER);
            for (WiperRecord r : allRecords) makeSet.add(r.make);
            allMakes.addAll(makeSet);

            System.out.println("[WiperDataService] Loaded " + allRecords.size() + " records across "
                    + allMakes.size() + " makes");

        } catch (Exception e) {
            throw new RuntimeException("Failed to load wiper data CSV", e);
        }
    }

    /** Handles quoted fields in CSV lines. */
    private String[] parseCsvLine(String line) {
        List<String> fields = new ArrayList<>();
        StringBuilder current = new StringBuilder();
        boolean inQuote = false;
        for (char c : line.toCharArray()) {
            if (c == '"') {
                inQuote = !inQuote;
            } else if (c == ',' && !inQuote) {
                fields.add(current.toString());
                current = new StringBuilder();
            } else {
                current.append(c);
            }
        }
        fields.add(current.toString());
        return fields.toArray(new String[0]);
    }

    // ── Public API ──────────────────────────────────────────────────

    public WiperRecord getBySlug(String slug) {
        if (!slug.startsWith("/")) slug = "/" + slug;
        return bySlug.get(slug);
    }

    public List<WiperRecord> getByMake(String makeSlug) {
        return byMake.getOrDefault(makeSlug.toLowerCase(), Collections.emptyList());
    }

    public List<ModelSummary> getModelsByMake(String makeSlug) {
        List<WiperRecord> records = getByMake(makeSlug);
        Map<String, ModelSummary> models = new LinkedHashMap<>();
        for (WiperRecord r : records) {
            String modelKey = r.model.toLowerCase().replace(" ", "-");
            models.computeIfAbsent(modelKey, k -> {
                ModelSummary ms = new ModelSummary();
                ms.name = r.model;
                ms.slug = modelKey;
                ms.minYear = r.year;
                ms.maxYear = r.year;
                ms.firstSlug = r.urlSlug;
                ms.count = 0;
                return ms;
            });
            ModelSummary ms = models.get(modelKey);
            ms.count++;
            if (r.year.compareTo(ms.minYear) < 0) { ms.minYear = r.year; ms.firstSlug = r.urlSlug; }
            if (r.year.compareTo(ms.maxYear) > 0)   ms.maxYear = r.year;
        }
        return models.values().stream()
                .sorted(Comparator.comparing(m -> m.name.toLowerCase()))
                .collect(Collectors.toList());
    }

    public List<WiperRecord> getByMakeModel(String makeSlug, String modelSlug) {
        return byMakeModel.getOrDefault(
                makeSlug.toLowerCase() + "|" + modelSlug.toLowerCase(),
                Collections.emptyList());
    }

    public List<String> getAllMakes() { return Collections.unmodifiableList(allMakes); }
    public Set<String>  getAllSlugs() { return Collections.unmodifiableSet(bySlug.keySet()); }
    public Set<String>  getAllMakeSlugs() { return Collections.unmodifiableSet(byMake.keySet()); }
    public int          getRecordCount() { return allRecords.size(); }

    public List<WiperRecord> getRelatedVehicles(WiperRecord current, int limit) {
        List<WiperRecord> related = new ArrayList<>();
        int currentYear = Integer.parseInt(current.year);

        // Same model, nearby years (±3)
        String makeModelKey = current.make.toLowerCase().replace(" ", "-")
                + "|" + current.model.toLowerCase().replace(" ", "-");
        for (WiperRecord r : byMakeModel.getOrDefault(makeModelKey, Collections.emptyList())) {
            if (!r.urlSlug.equals(current.urlSlug) && Math.abs(Integer.parseInt(r.year) - currentYear) <= 3)
                related.add(r);
        }

        // Same make, different models (one entry per model, same year)
        Set<String> seenModels = new HashSet<>();
        seenModels.add(current.model.toLowerCase());
        for (WiperRecord r : byMake.getOrDefault(current.make.toLowerCase().replace(" ", "-"), Collections.emptyList())) {
            String modelLower = r.model.toLowerCase();
            if (!seenModels.contains(modelLower) && r.year.equals(current.year)) {
                seenModels.add(modelLower);
                related.add(r);
            }
        }

        return related.size() > limit ? related.subList(0, limit) : related;
    }

    public List<ShopLink> buildShopLinks(String size) {
        List<ShopLink> links = new ArrayList<>();
        for (var entry : affiliateConfig.getEnabledRetailers().entrySet()) {
            AffiliateConfig.Retailer r = entry.getValue();
            ShopLink link = new ShopLink();
            link.key    = entry.getKey();
            link.name   = r.getName();
            link.icon   = r.getIcon();
            link.color  = r.getColor();
            link.url    = affiliateConfig.buildUrl(entry.getKey(), size);
            link.hasTag = r.getTag() != null && !r.getTag().isEmpty();
            links.add(link);
        }
        return links;
    }

    public String getMakeDisplayName(String makeSlug) {
        List<WiperRecord> records = getByMake(makeSlug);
        if (!records.isEmpty()) return records.get(0).make;
        return makeSlug.substring(0, 1).toUpperCase() + makeSlug.substring(1);
    }

    public static String getLogoUrlForMake(String makeName) {
        String slug = MAKE_LOGO_SLUGS.get(makeName.toLowerCase());
        return slug != null ? LOGO_BASE_URL + slug + ".png" : null;
    }

    public List<MakeInfo> getAllMakesWithLogos() {
        List<MakeInfo> result = new ArrayList<>();
        for (String make : allMakes) {
            MakeInfo info = new MakeInfo();
            info.name    = make;
            info.slug    = make.toLowerCase().replace(" ", "-");
            info.logoUrl = getLogoUrlForMake(make);
            result.add(info);
        }
        return result;
    }

    // ── Data classes ────────────────────────────────────────────────

    public static class WiperRecord {
        public String year, make, model, driverSize, passengerSize, rearSize, connectorType, notes, urlSlug;

        public boolean hasRear() { return rearSize != null && !rearSize.isEmpty(); }

        public String getTitle() { return year + " " + make + " " + model + " Wiper Blade Size"; }

        public String getDescription() {
            String desc = "The " + year + " " + make + " " + model + " uses " + driverSize
                    + " inch driver side and " + passengerSize + " inch passenger side wiper blades";
            if (hasRear()) desc += " with a " + rearSize + " inch rear blade";
            return desc + ". " + connectorType + " connector type.";
        }

        public String getLogoUrl()   { return getLogoUrlForMake(make); }
        public String getMakeSlug()  { return make.toLowerCase().replace(" ", "-"); }
    }

    public static class ModelSummary {
        public String name, slug, minYear, maxYear, firstSlug;
        public int count;
    }

    public static class ShopLink {
        public String key, name, icon, color, url;
        public boolean hasTag;
    }

    public static class MakeInfo {
        public String name, slug, logoUrl;
    }
}
