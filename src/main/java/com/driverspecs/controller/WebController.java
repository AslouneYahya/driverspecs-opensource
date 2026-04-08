package com.driverspecs.controller;

import com.driverspecs.service.WiperDataService;
import com.driverspecs.service.WiperDataService.*;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

/**
 * Handles all page routes.
 *
 * The wiper lookup uses a single dynamic route (/wiper-size/{slug}) that
 * resolves to either a make hub page or an individual vehicle page depending
 * on what the slug matches in the dataset.
 */
@Controller
public class WebController {

    private static final String BASE_URL = "https://driverspecs.com";

    private final WiperDataService wiperService;

    public WebController(WiperDataService wiperService) {
        this.wiperService = wiperService;
    }

    private void setSeo(Model model, String path, String title, String description) {
        model.addAttribute("pageTitle", title);
        model.addAttribute("pageDescription", description);
        model.addAttribute("pageUrl", BASE_URL + path);
        model.addAttribute("pagePath", path);
    }

    // ── Static pages ────────────────────────────────────────────────

    @GetMapping("/")
    public String index(Model model) {
        setSeo(model, "/",
            "DriverSpecs - Vehicle Specs & Wiper Blade Size Guide",
            "Find the exact wiper blade size for your vehicle. Free guides for every year, make, and model.");
        return "home";
    }

    @GetMapping("/about")
    public String about(Model model) {
        setSeo(model, "/about", "About DriverSpecs",
            "DriverSpecs provides accurate vehicle specifications and part size guides for every car owner.");
        return "about";
    }

    @GetMapping("/privacy")
    public String privacy(Model model) {
        setSeo(model, "/privacy", "Privacy Policy - DriverSpecs", "DriverSpecs privacy policy.");
        return "privacy";
    }

    @GetMapping("/privacy-policy")
    public String privacyPolicy() { return "redirect:/privacy"; }

    @GetMapping("/terms")
    public String terms(Model model) {
        setSeo(model, "/terms", "Terms of Service - DriverSpecs", "DriverSpecs terms of service.");
        return "terms";
    }

    @GetMapping("/contact")
    public String contact(Model model) {
        setSeo(model, "/contact", "Contact - DriverSpecs", "Contact DriverSpecs for support or feedback.");
        return "contact";
    }

    // ── Wiper size pages ────────────────────────────────────────────

    @GetMapping("/wiper-size")
    public String wiperSizeHub(Model model) {
        setSeo(model, "/wiper-size",
            "Wiper Blade Size Guide - Find Your Exact Size",
            "Look up the exact wiper blade size for any vehicle. Browse by make and model.");
        model.addAttribute("allMakesWithLogos", wiperService.getAllMakesWithLogos());
        model.addAttribute("totalVehicles", wiperService.getRecordCount());
        return "wiper-size";
    }

    /**
     * Resolves /wiper-size/{slug} to either a vehicle page or a make hub.
     * Vehicle slugs start with a year (e.g. "2019-honda-civic").
     * Make slugs are just the make name (e.g. "honda").
     */
    @GetMapping("/wiper-size/{slug}")
    public String wiperDynamic(@PathVariable String slug, Model model) {
        WiperRecord vehicle = wiperService.getBySlug("/wiper-size/" + slug);
        if (vehicle != null) return renderVehiclePage(vehicle, model);

        List<WiperRecord> makeRecords = wiperService.getByMake(slug);
        if (!makeRecords.isEmpty()) return renderMakePage(slug, model);

        throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Page not found");
    }

    private String renderVehiclePage(WiperRecord vehicle, Model model) {
        setSeo(model, vehicle.urlSlug, vehicle.getTitle(), vehicle.getDescription());

        model.addAttribute("vehicle", vehicle);
        model.addAttribute("driverShopLinks", wiperService.buildShopLinks(vehicle.driverSize));
        model.addAttribute("passengerShopLinks", wiperService.buildShopLinks(vehicle.passengerSize));
        if (vehicle.hasRear())
            model.addAttribute("rearShopLinks", wiperService.buildShopLinks(vehicle.rearSize));

        model.addAttribute("relatedVehicles", wiperService.getRelatedVehicles(vehicle, 8));

        String makeSlug  = vehicle.make.toLowerCase().replace(" ", "-");
        String modelSlug = vehicle.model.toLowerCase().replace(" ", "-");
        model.addAttribute("allYearsForModel", wiperService.getByMakeModel(makeSlug, modelSlug));

        model.addAttribute("breadcrumbMake", vehicle.make);
        model.addAttribute("breadcrumbMakeUrl", BASE_URL + "/wiper-size/" + makeSlug);

        return "wiper-vehicle";
    }

    private String renderMakePage(String makeSlug, Model model) {
        String makeName        = wiperService.getMakeDisplayName(makeSlug);
        List<ModelSummary> models = wiperService.getModelsByMake(makeSlug);

        setSeo(model, "/wiper-size/" + makeSlug,
            makeName + " Wiper Blade Size Guide - All Models",
            "Find the exact wiper blade size for any " + makeName + " model. "
                + models.size() + " models covered.");

        model.addAttribute("makeName", makeName);
        model.addAttribute("makeSlug", makeSlug);
        model.addAttribute("models", models);
        model.addAttribute("makeLogoUrl", WiperDataService.getLogoUrlForMake(makeName));

        return "wiper-make";
    }
}
