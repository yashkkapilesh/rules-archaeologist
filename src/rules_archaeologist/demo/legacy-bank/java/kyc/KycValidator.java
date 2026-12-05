package com.lakeshore.kyc;

import java.time.LocalDate;
import java.time.Period;
import java.util.List;
import java.util.Map;

/** Know-your-customer checks for new account applications (2014 online banking). */
public class KycValidator {

    private static final Map<String, Integer> ID_VALIDITY_YEARS =
        Map.of("PASSPORT", 10, "DRIVERS_LICENSE", 8, "STATE_ID", 8, "MILITARY_ID", 4);

    public void validate(Applicant applicant, List<Document> documents) {
        int age = Period.between(applicant.getBirthDate(), LocalDate.now()).getYears();
        if (age < 18) {
            throw new ValidationException("Applicant must be 18 or older");
        }
        if (!applicant.getCountry().equals("US")) {
            throw new ValidationException("Only US residents can open an account online");
        }
        double annualIncome = applicant.getAnnualIncome();
        if (annualIncome > 200000 && documents.size() < 2) {
            throw new ValidationException("High-income applicants need two proofs of income");
        }
        for (int i = 0; i < documents.size(); i++) {
            if (documents.get(i) == null) {
                continue;
            }
        }
    }

    public String riskBand(int creditScore) {
        switch (creditScore / 100) {
            case 8:
                return "LOW";
            case 7:
                return "MEDIUM";
            case 6:
                return "HIGH";
            default:
                return "DECLINE";
        }
    }
}
