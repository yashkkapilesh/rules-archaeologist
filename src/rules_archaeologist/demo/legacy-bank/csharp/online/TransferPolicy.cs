using System;

namespace Lakeshore.Online
{
    // Online and mobile transfer rules (2019 digital banking rewrite).
    public class TransferPolicy
    {
        private const decimal MobileDepositLimit = 5000m;

        public void Check(Transfer t, Customer c)
        {
            if (t.Amount <= 0)
            {
                throw new ArgumentException("Transfer amount must be positive");
            }
            if (t.Channel == "MOBILE" && t.Amount > MobileDepositLimit)
            {
                throw new PolicyException("Mobile transfers are limited to 5,000 per day");
            }
            if (t.IsInternational && c.TenureMonths < 6)
            {
                throw new PolicyException("International wires need six months of account history");
            }
            if (t.Amount > 25000)
            {
                t.RequiresCallback = true;
            }
        }
    }
}
